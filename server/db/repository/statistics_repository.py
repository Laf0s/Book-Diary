import sqlite3
import logging
from contextlib import closing
from datetime import datetime
from server.db.connection import DatabaseCore
logger = logging.getLogger(__name__)



class StatisticsRepository:

    def __init__(self, core: DatabaseCore):
        self.core = core

    def get_user_statistics(self, user_id: str) -> dict:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()

                cursor.execute("""
                               SELECT status, COUNT(*) as count
                               FROM books
                               WHERE user_id = ?
                               GROUP BY status
                               """, (user_id,))
                books_by_status = {row["status"]: row["count"] for row in cursor.fetchall()}

                cursor.execute("""
                               SELECT format, COUNT(*) as count
                               FROM books
                               WHERE user_id = ? AND format != ''
                               GROUP BY format
                               """, (user_id,))
                books_by_format = {row["format"]: row["count"] for row in cursor.fetchall()}

                cursor.execute("""
                               SELECT COUNT(DISTINCT date (rl.timestamp)) as reading_days,
                                      SUM(rl.pages_read_delta)            as total_pages
                               FROM reading_logs rl
                                        JOIN books b ON rl.book_id = b.id
                               WHERE b.user_id = ?
                               """, (user_id,))
                log_stats = cursor.fetchone()

                total_pages = log_stats["total_pages"] or 0
                total_days = log_stats["reading_days"] or 0

                cursor.execute("""
                               SELECT
                                   date (rl.timestamp) as read_date, SUM (rl.pages_read_delta) as daily_pages, GROUP_CONCAT(DISTINCT rl.book_id) as book_ids
                               FROM reading_logs rl
                                   JOIN books b
                               ON rl.book_id = b.id
                               WHERE b.user_id = ?
                               GROUP BY date (rl.timestamp)
                               ORDER BY read_date DESC
                               """, (user_id,))

                calendar = []
                read_dates = []
                for row in cursor.fetchall():
                    read_dates.append(row["read_date"])
                    calendar.append({
                        "date": row["read_date"],
                        "pages_read": row["daily_pages"],
                        "book_ids": row["book_ids"].split(",") if row["book_ids"] else []
                    })

                avg_pages_per_day = round(total_pages / total_days, 1) if total_days > 0 else 0.0

                current_streak, longest_streak = self._calculate_streaks(read_dates)

                return {
                    "total_books_read": books_by_status.get("completed", 0),
                    "total_pages_read": total_pages,
                    "total_reading_days": total_days,
                    "avg_pages_per_day": avg_pages_per_day,
                    "avg_days_per_book": 0.0,
                    "current_streak_days": current_streak,
                    "longest_streak_days": longest_streak,
                    "books_by_status": books_by_status,
                    "books_by_format": books_by_format,
                    "reading_calendar": calendar,
                    "yearly_goal": None,
                    "monthly_goal": None
                }

        except sqlite3.Error as e:
            logger.error(f"Помилка збору статистики: {e}")
            return {
                "total_books_read": 0, "total_pages_read": 0, "total_reading_days": 0,
                "avg_pages_per_day": 0.0, "avg_days_per_book": 0.0,
                "current_streak_days": 0, "longest_streak_days": 0,
                "books_by_status": {}, "books_by_format": {}, "reading_calendar": []
            }

    def _calculate_streaks(self, date_strings: list[str]) -> tuple[int, int]:
        if not date_strings:
            return 0, 0

        dates = sorted([datetime.strptime(d, "%Y-%m-%d").date() for d in date_strings], reverse=True)

        current_streak = 0
        longest_streak = 0
        temp_streak = 1

        today = datetime.now().date()

        if dates and (today - dates[0]).days <= 1:
            current_streak = 1
            for i in range(1, len(dates)):
                if (dates[i - 1] - dates[i]).days == 1:
                    current_streak += 1
                else:
                    break

        if dates:
            longest_streak = 1
            for i in range(1, len(dates)):
                diff = (dates[i - 1] - dates[i]).days
                if diff == 1:
                    temp_streak += 1
                    longest_streak = max(longest_streak, temp_streak)
                elif diff > 1:
                    temp_streak = 1

        return current_streak, longest_streak