import asyncio

from sqlalchemy import distinct, extract, func
from sqlmodel import select

from app.models.olympiad import Olympiad
from app.models.participation import Participation
from app.reports import make_report


async def annual_statistics(db, year):
    year_filter = extract("year", Olympiad.start_date) == year
    olympiads, draft, prepared, published = (await db.execute(
        select(
            func.count(),
            func.count().filter(Olympiad.protocol_status == "draft"),
            func.count().filter(Olympiad.protocol_status == "prepared"),
            func.count().filter(Olympiad.protocol_status == "published"),
        ).select_from(Olympiad).where(year_filter)
    )).one()
    public = Olympiad.protocol_status == "published"
    enrollments, students, winners, prize_winners, participants = (await db.execute(
        select(
            func.count(Participation.id),
            func.count(distinct(Participation.student_id)),
            func.count().filter(public, Participation.result == "winner"),
            func.count().filter(public, Participation.result == "prize"),
            func.count().filter(public, Participation.result == "participant"),
        ).select_from(Participation)
        .join(Olympiad, Olympiad.id == Participation.olympiad_id).where(year_filter)
    )).one()
    return {
        "year": year, "olympiads": olympiads, "draft": draft, "prepared": prepared,
        "published": published, "enrollments": enrollments, "students": students,
        "winners": winners, "prize_winners": prize_winners, "participants": participants,
    }


async def export_statistics(db, year):
    data = await annual_statistics(db, year)
    labels = {
        "olympiads": "Олимпиады", "draft": "Черновые протоколы",
        "prepared": "Подготовленные протоколы", "published": "Опубликованные протоколы",
        "enrollments": "Заявки", "students": "Уникальные студенты",
        "winners": "Победители", "prize_winners": "Призёры", "participants": "Участники",
    }
    return await asyncio.to_thread(
        make_report, f"Статистика за {year} год", ["Показатель", "Количество"],
        [[label, data[key]] for key, label in labels.items()], "xlsx", f"statistics_{year}",
    )
