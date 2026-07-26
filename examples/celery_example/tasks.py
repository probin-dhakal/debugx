"""Celery integration: capture a debug report whenever a task fails.

Run with:
    pip install celery
    celery -A examples.celery_example.tasks worker --loglevel=info

`task_failure` fires for any task in the app that raises, so this captures
crash context (including which task/args triggered it) without wrapping
every task body individually.
"""

from celery import Celery
from celery.signals import task_failure

from debugx import capture

app = Celery("debugx_example", broker="memory://", backend="cache+memory://")


@task_failure.connect
def on_task_failure(sender=None, task_id=None, exception=None, args=None, kwargs=None, **_) -> None:
    capture(
        exception=exception,
        output=["json"],
        output_directory="./crash_reports",
        extra={"task_id": task_id, "task_name": sender.name if sender else None, "args": args},
    )


@app.task
def divide(a: float, b: float) -> float:
    return a / b


if __name__ == "__main__":
    # Deliberately trigger the failure signal for demonstration.
    divide.apply(args=(1, 0))
