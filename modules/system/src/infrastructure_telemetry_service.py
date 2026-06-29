"""
Module: Service_Telemetry.py

Tujuan:
    Manajemen integrasi OpenTelemetry untuk distributed tracing dan metrics.

Masalah:
    Kesulitan dalam melacak request antar service dan memantau performa sistem secara real-time.

Solusi:
    Implementasi OpenTelemetryService yang mengonfigurasi Tracer dan Meter Provider dengan export ke endpoint OTLP.
"""
from typing import Optional, Dict, Callable

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import (
    ConsoleMetricExporter,
    PeriodicExportingMetricReader,
)
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.semconv.resource import ResourceAttributes

# Import config
from src.infrastructure._01_platform._01_config.Config_Loader import config


class OpenTelemetryService:
    """
    OpenTelemetry Service (The Dashboard).
    Manages Tracing and Metrics in a domain-agnostic way.
    """

    _instance = None
    _tracer_provider: Optional[TracerProvider] = None
    _meter_provider: Optional[MeterProvider] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(OpenTelemetryService, cls).__new__(cls)
        return cls._instance

    def initialize(self, service_name: Optional[str] = None):
        """
        Initialize OpenTelemetry SDK.
        
        Args:
            service_name: Service name for resource attributes
        """
        if self._initialized:
            return
            
        env = config.get("NODE_ENV", "development")
        service_name = service_name or config.get("SERVICE_NAME", "api-service")

        # Create resource with service attributes
        resource = Resource.create(
            {
                ResourceAttributes.SERVICE_NAME: service_name,
                ResourceAttributes.DEPLOYMENT_ENVIRONMENT: env,
                ResourceAttributes.SERVICE_VERSION: config.get("SERVICE_VERSION", "1.0.0"),
            }
        )

        # --- Tracing Initialization ---
        self._tracer_provider = TracerProvider(resource=resource)

        # Select exporter based on environment
        if env == "production":
            otlp_endpoint = config.get(
                "OTLP_ENDPOINT", 
                "http://localhost:4318/v1/traces"
            )
            span_exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
        else:
            span_exporter = ConsoleSpanExporter()

        # Add batch processor for efficient export
        processor = BatchSpanProcessor(span_exporter)
        self._tracer_provider.add_span_processor(processor)

        # Set as global tracer provider
        trace.set_tracer_provider(self._tracer_provider)

        # --- Metrics Initialization ---
        # For non-production, use console exporter
        if env != "production":
            metric_reader = PeriodicExportingMetricReader(
                ConsoleMetricExporter(), 
                export_interval_millis=60000  # 1 minute
            )
            self._meter_provider = MeterProvider(
                resource=resource, 
                metric_readers=[metric_reader]
            )
            metrics.set_meter_provider(self._meter_provider)
        else:
            # In production, you would set up OTLP metric exporter
            # For now, we'll just create a MeterProvider without exporters
            self._meter_provider = MeterProvider(resource=resource)
            metrics.set_meter_provider(self._meter_provider)

        self._initialized = True
        print(f"📡 OpenTelemetry SDK initialized for service: {service_name}")

    def get_tracer(self, name: str = "app-tracer"):
        """
        Get a tracer instance.
        
        Args:
            name: Tracer name
            
        Returns:
            Tracer instance
        """
        if not self._initialized:
            self.initialize()
        return trace.get_tracer(name)

    def get_meter(self, name: str):
        """
        Get a meter instance.
        
        Args:
            name: Meter name
            
        Returns:
            Meter instance
            
        Raises:
            RuntimeError: If meter provider is not initialized
        """
        if not self._initialized:
            self.initialize()
            
        if not self._meter_provider:
            raise RuntimeError(
                "MeterProvider not initialized. Call initialize() first."
            )
        return metrics.get_meter(name)

    def create_business_metrics(self) -> Dict[str, Callable]:
        """
        Create generic business metrics that can be used across domains.
        
        Returns:
            Dictionary of metric recording functions
        """
        meter = self.get_meter("business-metrics")

        # Generic counters
        operation_counter = meter.create_counter(
            "operations.total", 
            description="Total number of operations",
            unit="1"
        )

        # Generic histogram for operation duration
        operation_duration = meter.create_histogram(
            "operation.duration",
            description="Operation duration in milliseconds",
            unit="ms",
        )

        # Generic error counter
        error_counter = meter.create_counter(
            "errors.total", 
            description="Total number of errors",
            unit="1"
        )

        # Generic success/failure counters
        success_counter = meter.create_counter(
            "operations.success", 
            description="Number of successful operations",
            unit="1"
        )

        failure_counter = meter.create_counter(
            "operations.failure", 
            description="Number of failed operations",
            unit="1"
        )

        return {
            "record_operation": lambda operation_type, status: (
                operation_counter.add(1, {"operation_type": operation_type}),
                success_counter.add(1, {"operation_type": operation_type}) 
                    if status == "success" 
                    else failure_counter.add(1, {"operation_type": operation_type})
            ),
            "record_operation_duration": lambda duration, operation_type, status: 
                operation_duration.record(
                    duration, 
                    {"operation_type": operation_type, "status": status}
                ),
            "record_error": lambda error_type, component: error_counter.add(
                1, {"error_type": error_type, "component": component}
            ),
        }

    def shutdown(self):
        """Shutdown OpenTelemetry providers."""
        if self._tracer_provider:
            self._tracer_provider.shutdown()
            self._tracer_provider = None
        
        self._meter_provider = None
        self._initialized = False


# Decorator for tracing
def trace_span(operation_name: str, attributes: Optional[Dict] = None):
    """
    Decorator to trace function execution.
    
    Args:
        operation_name: Name of the operation
        attributes: Additional span attributes
    
    Returns:
        Decorator function
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            tracer = trace.get_tracer("app-tracer")
            with tracer.start_as_current_span(operation_name) as span:
                try:
                    # Set basic attributes
                    span.set_attribute("function.name", func.__name__)
                    span.set_attribute("function.module", func.__module__)
                    
                    # Add custom attributes if provided
                    if attributes:
                        for key, value in attributes.items():
                            span.set_attribute(key, value)
                    
                    # Execute function
                    result = func(*args, **kwargs)
                    
                    # Mark as successful
                    span.set_status(trace.Status(trace.StatusCode.OK))
                    return result
                    
                except Exception as e:
                    # Mark as error and record exception
                    span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                    span.record_exception(e)
                    raise
        
        return wrapper
    
    return decorator


# Global Instance
telemetry = OpenTelemetryService()
