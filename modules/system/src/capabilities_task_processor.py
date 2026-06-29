"""
Module: capabilities_task_processor.py

Purpose:
    Definition of task functions (tasks) executed by asynchronous worker.

Problem:
    Separation of task execution logic from queue manager infrastructure to avoid circular dependencies.

Solution:
    Provides standalone functions (such as send_email_task) that can be serialized and executed by RQ worker.
"""
from typing import Optional, Dict, Any
from src.infrastructure._01_platform._02_observability.Logger_Structured import Logger_Structured

logger = Logger_Structured(__name__)

def send_email_task(email: str, subject: str, content: str) -> Dict[str, Any]:
    """
    Task to send email - to be executed by RQ worker
    """
    try:
        logger.info(
            "Starting email task",
            extra={
                'email': email,
                'subject': subject,
                'task_type': 'send_email'
            }
        )
        
        # Simulate email sending logic
        # In production, integrate with your email service (SendGrid, AWS SES, etc.)
        # import smtplib
        # from email.mime.text import MIMEText
        # from email.mime.multipart import MIMEMultipart
        
        # For now, just log and simulate success
        logger.info(
            "Email sent successfully",
            extra={
                'email': email,
                'subject': subject,
                'task_type': 'send_email'
            }
        )
        
        return {
            'status': 'success',
            'email': email,
            'subject': subject,
            'message': 'Email sent successfully'
        }
        
    except Exception as e:
        logger.error(
            "Failed to send email",
            extra={
                'email': email,
                'subject': subject,
                'error': str(e),
                'error_type': type(e).__name__,
                'task_type': 'send_email'
            },
            exc_info=True
        )
        raise

def process_data_task(data: Dict[str, Any], processor_type: str) -> Dict[str, Any]:
    """Generic data processing task"""
    try:
        logger.info(
            "Starting data processing task",
            extra={
                'processor_type': processor_type,
                'data_keys': list(data.keys()),
                'task_type': 'process_data'
            }
        )
        
        # Process data based on processor_type
        result = {
            'processed': True,
            'processor': processor_type,
            'original_size': len(str(data))
        }
        
        logger.info(
            "Data processing task completed",
            extra={
                'processor_type': processor_type,
                'result': result,
                'task_type': 'process_data'
            }
        )
        
        return result
        
    except Exception as e:
        logger.error(
            "Data processing task failed",
            extra={
                'processor_type': processor_type,
                'error': str(e),
                'task_type': 'process_data'
            },
            exc_info=True
        )
        raise
