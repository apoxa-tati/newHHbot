from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.asyncio import AsyncIOExecutor
import logging
from typing import Callable, Optional, Any


logger = logging.getLogger(__name__)


class BotScheduler:
    def __init__(self):
        self.scheduler = None

    def init_scheduler(self):
        """Initialize the scheduler"""
        if self.scheduler is None:
            jobstores = {
                'default': MemoryJobStore()
            }
            executors = {
                'default': AsyncIOExecutor()
            }
            job_defaults = {
                'coalesce': False,
                'max_instances': 3
            }
            
            self.scheduler = AsyncIOScheduler(
                jobstores=jobstores,
                executors=executors,
                job_defaults=job_defaults
            )
            
            logger.info("Scheduler initialized successfully")
        
        return self.scheduler

    def start(self):
        """Start the scheduler"""
        if self.scheduler and not self.scheduler.running:
            self.scheduler.start()
            logger.info("Scheduler started")
        else:
            logger.warning("Scheduler already running or not initialized")

    def shutdown(self):
        """Shutdown the scheduler"""
        if self.scheduler and self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler shutdown")
        else:
            logger.warning("Scheduler not running or not initialized")

    def add_job(
        self, 
        func: Callable, 
        trigger: str, 
        *args, 
        id: Optional[str] = None, 
        name: Optional[str] = None, 
        **kwargs
    ):
        """Add a job to the scheduler"""
        if not self.scheduler:
            raise RuntimeError("Scheduler not initialized. Call init_scheduler() first.")
        
        job = self.scheduler.add_job(
            func=func,
            trigger=trigger,
            id=id,
            name=name,
            args=args,
            **kwargs
        )
        
        logger.info(f"Job added: {name or id or 'unnamed job'}")
        return job

    def remove_job(self, job_id: str):
        """Remove a job by ID"""
        if self.scheduler:
            self.scheduler.remove_job(job_id)
            logger.info(f"Job removed: {job_id}")

    def get_jobs(self):
        """Get list of all jobs"""
        if self.scheduler:
            return self.scheduler.get_jobs()
        return []


# Global scheduler instance
bot_scheduler = BotScheduler()


def setup_scheduler():
    """Setup and start the scheduler"""
    scheduler = bot_scheduler.init_scheduler()
    bot_scheduler.start()
    
    # Example job - can be removed or modified later
    # bot_scheduler.add_job(
    #     func=example_job,
    #     trigger="interval",
    #     minutes=30,
    #     id="example_job",
    #     name="Example Job"
    # )
    
    logger.info("Scheduler setup complete")


def cleanup_scheduler():
    """Clean up the scheduler"""
    bot_scheduler.shutdown()
    logger.info("Scheduler cleaned up")


async def example_job():
    """Example job function - this can be removed or modified later"""
    logger.info("Example job executed")