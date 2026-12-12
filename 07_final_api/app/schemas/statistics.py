from app.schemas.api_model import ApiModel


class StatisticsRead(ApiModel):
    year: int
    olympiads: int
    draft: int
    prepared: int
    published: int
    enrollments: int
    students: int
    winners: int
    prize_winners: int
    participants: int
