"""
Module: Scheduler_Service.py

Purpose:
    Routine task scheduling service (cron jobs) using APScheduler.

Problem:
    A mechanism is needed to run periodic tasks (such as cleanup or settlement) with clustering support (preventing double execution).

Solution:
    SchedulerService uses AsyncIOScheduler for task management and LockManager to ensure a task is run by only one instance.
"""
import asyncio
from typing import Dict, Any, Callable, Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from redis import Redis
from src.infrastructure._06_scheduling._03_locks.Lock_Distributed import LockManager
from src.infrastructure._01_platform._02_observability.Logger_Structured import Logger_Structured
from src.infrastructure._01_platform._01_config import config

class SchedulerService:
    """Main cron job scheduler using APScheduler"""
    
    def __init__(self, redis_client: Optional[Redis] = None):
        # Initialize config
        self.config = config
        
        # Lazy Init
        self.redis = redis_client
        self.scheduler = AsyncIOScheduler()
        self.lock_manager = None # Init later
        self.logger = Logger_Structured(__name__)
        self.jobs_map: Dict[str, Dict[str, Any]] = {}
        
    def initialize(self):
        """Initialize Redis connection and Lock Manager"""
        if self.redis is None:
            from redis import Redis as RedisClient
            self.redis = RedisClient(
                host=self.config.get('REDIS_HOST'),
                port=self.config.get('REDIS_PORT'),
                db=self.config.get('REDIS_DB'),
                password=self.config.get('REDIS_PASSWORD'),
                decode_responses=True
            )
        
        self.lock_manager = LockManager(self.redis)
    
    def start(self):
        """Start the scheduler with registered jobs"""
        # Ensure initialized
        if self.lock_manager is None:
            self.initialize()
            
        try:
            # Register jobs from configuration
            self._register_jobs()
            
            # Log schedule map
            self.logger.info(
                "Starting scheduler with registered jobs",
                extra={
                    'total_jobs': len(self.jobs_map),
                    'jobs': list(self.jobs_map.keys()),
                    'schedule_details': self.jobs_map
                }
            )
            
            self.scheduler.start()
            self.logger.info("Scheduler started successfully")
            
        except Exception as e:
            self.logger.error(
                "Failed to start scheduler",
                extra={'error': str(e), 'error_type': type(e).__name__},
                exc_info=True
            )
            raise
    
    def _register_jobs(self):
        """Register jobs from configuration"""
        # Example: Get job configurations from config
        job_configs = self.config.get('SCHEDULER_JOBS') or {}
        
        for job_name, job_config in job_configs.items():
            self.add_job(
                job_id=job_name,
                func=self._get_job_function(job_config['module'], job_config['function']),
                trigger=CronTrigger.from_crontab(job_config['cron_expression']),
                name=job_config.get('name', job_name),
                args=job_config.get('args', []),
                kwargs=job_config.get('kwargs', {})
            )
    
    def _get_job_function(self, module_path: str, func_name: str) -> Callable:
        """Dynamically import job function"""
        import importlib
        module = importlib.import_module(module_path)
        return getattr(module, func_name)
    
    def add_job(
        self, 
        job_id: str, 
        func: Callable, 
        trigger: CronTrigger, 
        name: Optional[str] = None,
        args: Optional[list] = None,
        kwargs: Optional[dict] = None
    ):
        """Add a job to the scheduler"""
        job = self.scheduler.add_job(
            func=func,
            trigger=trigger,
            id=job_id,
            name=name or job_id,
            args=args or [],
            kwargs=kwargs or {},
            misfire_grace_time=60,
            coalesce=True,
            max_instances=1
        )
        
        self.jobs_map[job_id] = {
            'name': job.name,
            'next_run_time': str(job.next_run_time) if job.next_run_time else None,
            'trigger': str(job.trigger)
        }
        
        self.logger.info(
            "Job registered to scheduler",
            extra={
                'job_id': job_id,
                'job_name': job.name,
                'next_run_time': str(job.next_run_time),
                'trigger': str(job.trigger)
            }
        )
    
    async def _run_daily_settlement(self):
        """Example job function with distributed lock"""
        lock_name = "daily_settlement"
        
        try:
            with self.lock_manager.lock(lock_name, timeout=300):
                self.logger.info(
                    "Starting daily settlement job",
                    extra={'lock_name': lock_name, 'job_type': 'daily_settlement'}
                )
                
                # Job logic here
                # ...
                
                self.logger.info(
                    "Daily settlement job completed successfully",
                    extra={'lock_name': lock_name, 'job_type': 'daily_settlement'}
                )
                
        except Exception as e:
            self.logger.error(
                "Daily settlement job failed",
                extra={
                    'lock_name': lock_name,
                    'job_type': 'daily_settlement',
                    'error': str(e),
                    'error_type': type(e).__name__
                },
                exc_info=True
            )
            raise
    
    def stop(self):
        """Stop the scheduler gracefully"""
        self.logger.info("Stopping scheduler")
        self.scheduler.shutdown(wait=True)
        self.close()
        self.logger.info("Scheduler stopped")

    def close(self):
        """Close Redis connection"""
        if self.redis:
            self.redis.close()
