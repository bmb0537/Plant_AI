import signal
import sys
from apscheduler.schedulers.blocking import BlockingScheduler
from hardware.sensors import SensorHub
from hardware.actuators import ActuatorController
from agent.react_loop import PlantAgent
from config import CHECK_INTERVAL_MINUTES
from logger import logger

sensor_hub = None
actuator_ctrl = None
agent = None


def run_agent_cycle():
    try:
        agent.run_once()
    except Exception as e:
        logger.error(f"Agent cycle error: {e}", exc_info=True)


def shutdown(sig, frame):
    logger.info("Shutting down...")
    if sensor_hub:
        sensor_hub.cleanup()
    if actuator_ctrl:
        actuator_ctrl.cleanup()
    sys.exit(0)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    logger.info("Plant AI starting up...")
    sensor_hub = SensorHub()
    actuator_ctrl = ActuatorController()
    agent = PlantAgent(sensor_hub, actuator_ctrl)

    # 启动时立即执行一次
    run_agent_cycle()

    # 之后每 CHECK_INTERVAL_MINUTES 执行一次
    scheduler = BlockingScheduler()
    scheduler.add_job(run_agent_cycle, 'interval',
                      minutes=CHECK_INTERVAL_MINUTES)
    logger.info(f"Scheduler started, interval={CHECK_INTERVAL_MINUTES}min")
    scheduler.start()
