from datetime import date, datetime

from app.config import Settings
from app.s3_backup import two_months_ago
from app.scheduler import (
    MOSCOW_TIMEZONE,
    create_scheduler,
    orthodox_easter,
    variable_holiday_greeting,
)


def test_new_year_scheduler_configuration():
    scheduler = create_scheduler(object())
    new_year_job = scheduler.get_job("new-year-greeting")
    womens_day_job = scheduler.get_job("womens-day-greeting")

    assert new_year_job is not None
    assert womens_day_job is not None
    new_year_fields = {field.name: str(field) for field in new_year_job.trigger.fields}
    womens_day_fields = {field.name: str(field) for field in womens_day_job.trigger.fields}
    assert new_year_fields["month"] == "1"
    assert new_year_fields["day"] == "1"
    assert new_year_fields["hour"] == "0"
    assert new_year_fields["minute"] == "0"
    assert womens_day_fields["month"] == "3"
    assert womens_day_fields["day"] == "8"
    assert womens_day_fields["hour"] == "8"
    assert womens_day_fields["minute"] == "0"
    assert str(new_year_job.trigger.timezone) == str(MOSCOW_TIMEZONE)
    assert str(womens_day_job.trigger.timezone) == str(MOSCOW_TIMEZONE)


def test_s3_backup_is_scheduled_only_when_enabled():
    disabled = create_scheduler(object(), settings=Settings(s3_backup_enabled=False))
    enabled = create_scheduler(object(), settings=Settings(s3_backup_enabled=True))

    assert disabled.get_job("s3-database-backup") is None
    assert enabled.get_job("s3-database-backup") is not None
    fields = {
        field.name: str(field)
        for field in enabled.get_job("s3-database-backup").trigger.fields
    }
    assert fields["day_of_week"] == "mon"
    assert fields["hour"] == "6"
    assert fields["minute"] == "0"


def test_two_months_ago_handles_shorter_month():
    value = datetime(2026, 5, 31, tzinfo=MOSCOW_TIMEZONE)

    assert two_months_ago(value) == datetime(2026, 3, 31, tzinfo=MOSCOW_TIMEZONE)


def test_scheduler_moves_passed_variable_holiday_to_next_year():
    for start_date, greeting in (
        (datetime(2026, 1, 15, 9, 0), "old_new_year"),
        (datetime(2026, 2, 23, 9, 0), "maslenitsa"),
        (datetime(2026, 4, 13, 9, 0), "easter"),
    ):
        scheduler = create_scheduler(
            object(),
            start_date.replace(tzinfo=MOSCOW_TIMEZONE),
        )

        matching_jobs = [
            job for job in scheduler.get_jobs() if job.id.startswith(f"{greeting}-")
        ]
        assert any("-2027-" in job.id for job in matching_jobs)
        assert not any("-2026-" in job.id for job in matching_jobs)


def test_variable_holiday_dates():
    assert orthodox_easter(2026) == date(2026, 4, 12)
    assert variable_holiday_greeting(date(2026, 1, 14)) == "old_new_year"
    assert variable_holiday_greeting(date(2026, 2, 22)) == "maslenitsa"
    assert variable_holiday_greeting(date(2026, 4, 12)) == "easter"
