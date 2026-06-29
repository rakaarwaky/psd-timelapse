"""
Module: Manager_Queue.py

Tujuan:
    Manager antrian untuk tugas-tugas yang tertunda (delayed tasks) menggunakan RQ.

Masalah:
    Beberapa tugas (seperti pengiriman email pengingat) harus dijadwalkan untuk dijalankan beberapa menit atau jam di masa depan secara persisten.

Solusi:
    DelayedQueueManager memanfaatkan Redis Queue (RQ) untuk menjadwalkan fungsi asinkron dengan dukungan delay dan monitoring status job.
"""
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from redis import Redis
from rq import Queue
from rq.job import Job
from src.infrastructure._01_platform._02_observability.Logger_Structured import Logger_Structured
from src.infrastructure._01_platform._01_config import config

class DelayedQueueManager:
    """Manager for delayed (scheduled) jobs using RQ (Redis Queue)"""
    
    def __init__(
        self, 
        redis_client: Optional[Redis] = None, 
        queue_name: str = "default"
    ):
        # Initialize config
        self.config = config
        
        # Lazy Init
        self.redis = redis_client
        self.queue_name = queue_name
        self.queue = None # Init later
        self.logger = Logger_Structured(__name__)
        
    def initialize(self):
        """Initialize Redis connection and Queue"""
        if self.redis is None:
            from redis import Redis as RedisClient
            self.redis = RedisClient(
                host=self.config.get('REDIS_HOST'),
                port=self.config.get('REDIS_PORT'),
                db=self.config.get('REDIS_DB'),
                password=self.config.get('REDIS_PASSWORD'),
                decode_responses=True
            )
        
        self.queue = Queue(self.queue_name, connection=self.redis)
    
    def schedule_email_reminder(
        self, 
        email: str, 
        subject: str, 
        content: str,
        scheduled_time: datetime,
        job_timeout: int = 300
    ) -> str:
        """Schedule an email reminder job"""
        try:
            # Calculate delay in seconds
            now = datetime.now()
            delay_seconds = max(0, int((scheduled_time - now).total_seconds()))
            
            # Enqueue job with delay
            job: Job = self.queue.enqueue_in(
                timedelta(seconds=delay_seconds),
                'src.infrastructure._06_scheduling._02_delayed.tasks.send_email_task',
                args=(email, subject, content),
                job_timeout=job_timeout,
                result_ttl=86400  # Keep result for 24 hours
            )
            
            self.logger.info(
                "Email reminder job scheduled",
                extra={
                    'job_id': job.id,
                    'queue': self.queue_name,
                    'email': email,
                    'scheduled_time': scheduled_time.isoformat(),
                    'delay_seconds': delay_seconds,
                    'job_timeout': job_timeout
                }
            )
            
            return job.id
            
        except Exception as e:
            self.logger.error(
                "Failed to schedule email reminder",
                extra={
                    'email': email,
                    'scheduled_time': scheduled_time.isoformat(),
                    'error': str(e),
                    'error_type': type(e).__name__
                },
                exc_info=True
            )
            raise
    
    def schedule_job(
        self,
        func: str,
        args: tuple = (),
        kwargs: Dict[str, Any] = None,
        scheduled_time: Optional[datetime] = None,
        delay_seconds: Optional[int] = None,
        job_id: Optional[str] = None,
        job_timeout: int = 300
    ) -> str:
        """Schedule a generic delayed job"""
        try:
            job_kwargs = {
                'args': args,
                'kwargs': kwargs or {},
                'job_timeout': job_timeout,
                'result_ttl': 86400
            }
            
            if job_id:
                job_kwargs['job_id'] = job_id
            
            if scheduled_time:
                now = datetime.now()
                delay = max(0, int((scheduled_time - now).total_seconds()))
                job: Job = self.queue.enqueue_in(
                    timedelta(seconds=delay),
                    func,
                    **job_kwargs
                )
            elif delay_seconds:
                job: Job = self.queue.enqueue_in(
                    timedelta(seconds=delay_seconds),
                    func,
                    **job_kwargs
                )
            else:
                job: Job = self.queue.enqueue(
                    func,
                    **job_kwargs
                )
            
            self.logger.info(
                "Job scheduled",
                extra={
                    'job_id': job.id,
                    'queue': self.queue_name,
                    'function': func,
                    'scheduled_delay': delay_seconds or (delay if scheduled_time else 0),
                    'job_timeout': job_timeout
                }
            )
            
            return job.id
            
        except Exception as e:
            self.logger.error(
                "Failed to schedule job",
                extra={
                    'function': func,
                    'error': str(e),
                    'error_type': type(e).__name__
                },
                exc_info=True
            )
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """Get queue statistics"""
        stats = {
            'queue_name': self.queue_name,
            'count': self.queue.count,
            'failed_job_registry_count': self.queue.failed_job_registry.count,
            'scheduled_job_registry_count': self.queue.scheduled_job_registry.count,
            'connection_info': {
                'host': self.redis.connection_pool.connection_kwargs.get('host'),
                'port': self.redis.connection_pool.connection_kwargs.get('port'),
                'db': self.redis.connection_pool.connection_kwargs.get('db')
            }
        }
        
        self.logger.debug(
            "Queue statistics retrieved",
            extra={'stats': stats}
        )
        
        return stats
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job status by ID"""
        try:
            job = Job.fetch(job_id, connection=self.redis)
            
            status = {
                'job_id': job.id,
                'status': job.get_status(),
                'created_at': job.created_at.isoformat() if job.created_at else None,
                'enqueued_at': job.enqueued_at.isoformat() if job.enqueued_at else None,
                'result': job.result,
                'exc_info': job.exc_info,
                'meta': job.meta
            }
            
            self.logger.debug(
                "Job status retrieved",
                extra={'job_id': job_id, 'status': job.get_status()}
            )
            
            return status
            
        except Exception as e:
            self.logger.warning(
                "Failed to retrieve job status",
                extra={'job_id': job_id, 'error': str(e)}
            )
            return None

    def close(self):
        """Close Redis connection"""
        if self.redis:
            self.redis.close()
