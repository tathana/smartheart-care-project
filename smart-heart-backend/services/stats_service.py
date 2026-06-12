import logging
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models import EcgSession, SessionResult

logger = logging.getLogger(__name__)

class StatsService:
    """Aggregates statistics across all sessions for the dashboard overview."""

    @staticmethod
    def get_dashboard_stats(db: Session, allowed_user_ids: list = None) -> dict:
        query = db.query(EcgSession)
        if allowed_user_ids is not None:
            query = query.filter(EcgSession.user_id.in_(allowed_user_ids))
        sessions = query.all()
        
        total = len(sessions)
        refused = sum(1 for s in sessions if str(s.status).lower() in ("refused", "sessionstatus.refused"))
        
        normal = 0
        abnormal = 0
        
        completed_sessions = [s for s in sessions if str(s.status).lower() in ("completed", "sessionstatus.completed")]
        for s in completed_sessions:
            if s.session_result:
                label = str(s.session_result.final_label).lower()
                if label in ("af", "pac", "pvc", "predictionlabel.af", "predictionlabel.pac", "predictionlabel.pvc"):
                    abnormal += 1
                else:
                    normal += 1
            else:
                normal += 1

        # Average heart rate
        hr_values = [s.avg_heart_rate for s in sessions if s.avg_heart_rate is not None]
        avg_hr = round(sum(hr_values) / len(hr_values), 1) if hr_values else None

        # HR trend (last 10 sessions ordered by time)
        recent = sorted([s for s in sessions if s.avg_heart_rate], key=lambda x: x.start_time)[-10:]
        hr_trend = [
            {
                "session_id": s.session_id,
                "time": s.start_time.isoformat(),
                "heart_rate": round(s.avg_heart_rate, 1),
                "status": str(s.status)
            }
            for s in recent
        ]

        return {
            "total_sessions": total,
            "normal_count": normal,
            "abnormal_count": abnormal,
            "refused_count": refused,
            "avg_heart_rate": avg_hr,
            "hr_trend": hr_trend,
        }
