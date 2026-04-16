import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot
from database import models
from datetime import datetime

logger = logging.getLogger(__name__)

async def send_scheduled_message(bot: Bot, notification_id: int, user_id: int, message: str):
    try:
        await bot.send_message(chat_id=user_id, text=message)
        await models.mark_notification_sent(notification_id)
        logger.info(f"Sent notification {notification_id} to user {user_id}")
    except Exception as e:
        logger.error(f"Failed to send notification {notification_id} to user {user_id}: {e}")

def setup_scheduler() -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="Asia/Tashkent")
    return scheduler

async def load_pending_notifications(scheduler: AsyncIOScheduler, bot: Bot):
    pending = await models.get_pending_notifications()
    for n in pending:
        send_time_str = n['send_time']
        try:
            send_time = datetime.strptime(send_time_str, "%Y-%m-%d %H:%M")
            # Convert naive send_time to timezone aware manually or rely on APScheduler
            # Since APScheduler is set to Asia/Tashkent, naive datetimes passed to it
            # will be localized to Asia/Tashkent automatically.
            now = datetime.now()
            if send_time <= now:
                # Send immediately if time has passed
                scheduler.add_job(
                    send_scheduled_message,
                    kwargs={'bot': bot, 'notification_id': n['id'], 'user_id': n['user_id'], 'message': n['message']}
                )
            else:
                scheduler.add_job(
                    send_scheduled_message,
                    'date',
                    run_date=send_time,
                    kwargs={'bot': bot, 'notification_id': n['id'], 'user_id': n['user_id'], 'message': n['message']},
                    id=f"notif_{n['id']}",
                    replace_existing=True
                )
        except ValueError as e:
            logger.error(f"Invalid date format for notification {n['id']}: {e}")

def schedule_new_notification(scheduler: AsyncIOScheduler, bot: Bot, notification_id: int, user_id: int, message: str, send_time: datetime):
    scheduler.add_job(
        send_scheduled_message,
        'date',
        run_date=send_time,
        kwargs={'bot': bot, 'notification_id': notification_id, 'user_id': user_id, 'message': message},
        id=f"notif_{notification_id}",
        replace_existing=True
    )

def schedule_daily_notification(scheduler: AsyncIOScheduler, bot: Bot, user_id: int, message: str, hh: int, mm: int):
    scheduler.add_job(
        send_daily_message,
        'cron',
        hour=hh,
        minute=mm,
        kwargs={'bot': bot, 'user_id': user_id, 'message': message},
        id=f"daily_{user_id}",
        replace_existing=True
    )

async def send_daily_message(bot: Bot, user_id: int, message: str):
    try:
        await bot.send_message(chat_id=user_id, text=message)
        logger.info(f"Sent daily scheduled notification to user {user_id}")
    except Exception as e:
        logger.error(f"Failed to send daily scheduled notification to user {user_id}: {e}")

async def load_daily_schedules(scheduler: AsyncIOScheduler, bot: Bot):
    schedules = await models.get_daily_schedules()
    for s in schedules:
        user_id = s['user_id']
        message = s['message']
        time_str = s['send_time']
        try:
            hh, mm = map(int, time_str.split(':'))
            schedule_daily_notification(scheduler, bot, user_id, message, hh, mm)
        except Exception as e:
            logger.error(f"Failed to load daily schedule for user {user_id}: {e}")
