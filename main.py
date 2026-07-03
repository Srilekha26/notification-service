"""
main.py: the assembly point. This file's only job is to wire everything
together and start the app. No business logic lives here.
 
Think of it as the plug board:
  - lifespan: startup (init DB, start worker) and shutdown (cancel worker)
  - include_router: registers all HTTP entry points
  - That's it.
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from db import init_db
from routers.orders_router import router
# from routers.subscriber_router import router as subscriber_router  # add as you build
# from routers.delivery_router import router as delivery_router
# from workers.fanout_worker import fanout_worker
 
logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "message": "%(message)s"}'
)
logger = logging.getLogger(__name__)
 
 
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: init DB tables, start background fanout worker.
    Shutdown: cancel the worker gracefully.
 
    The fanout worker runs as an asyncio task — same event loop as FastAPI,
    no separate process needed since the work is I/O-bound not CPU-bound.
    """
    logger.info("Starting up — initialising DB")
    await init_db()
 
    logger.info("Starting fanout worker")
    # worker_task = asyncio.create_task(fanout_worker())
 
    yield  # app is running here
 
    logger.info("Shutting down — cancelling fanout worker")
    # worker_task.cancel()
    # try:
    #     await worker_task
    # except asyncio.CancelledError:
    #     logger.info("Fanout worker stopped cleanly")
 
 
app = FastAPI(
    title="Order Notification Service",
    lifespan=lifespan,
)
 
# Register routers — each router owns a resource prefix (/orders, /subscribers etc)
app.include_router(router)
# app.include_router(subscriber_router)  # wire in as you build each vertical slice
# app.include_router(delivery_router)
 