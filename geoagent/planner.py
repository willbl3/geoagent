"""Small grammar. Neither request text nor planner output is executable."""

import re
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

LibraryId = Annotated[str, Field(pattern=r"^libraries-[0-9]{1,15}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False, frozen=True)


class Point(Strict):
    lon: float = Field(ge=-97.2, le=-96.4)
    lat: float = Field(ge=32.5, le=33.1)


class Question(Strict):
    text: str = Field(min_length=1, max_length=180)
    library: LibraryId | None = None
    point: Point | None = None


class Parks(Strict):
    op: Literal["parks", "count"]
    name: str | None = Field(default=None, min_length=1, max_length=64)


class Nearby(Strict):
    op: Literal["libraries_near_parks"]
    miles: float = Field(gt=0, le=10)


class Around(Strict):
    op: Literal["parks_near_library"]
    miles: float = Field(gt=0, le=10)
    library: LibraryId


class Nearest(Strict):
    op: Literal["nearest"]
    point: Point
    limit: int = Field(ge=1, le=20)


Plan = Annotated[Parks | Nearby | Around | Nearest, Field(discriminator="op")]
PLAN = TypeAdapter(Plan)


class Planner(Protocol):
    def plan(self, question: Question) -> Plan: ...


WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
NUMBERS = {word: i for i, word in enumerate(WORDS, start=1)}
NUMBER = r"(\d{1,2}(?:\.\d{1,3})?|" + "|".join(NUMBERS) + ")"


def number(value: str) -> float:
    return float(NUMBERS.get(value, value))


class LocalPlanner:
    def plan(self, question: Question) -> Plan:
        text = " ".join(question.text.lower().split()).rstrip(".?!")
        text = re.sub(r"^please ", "", text)
        text = re.sub(r"^(show|display|find|list|map)( me)? (all |the )?", "", text)
        text = re.sub(r"\bpublic (parks|libraries)\b", r"\1", text)
        text = re.sub(r" (in|within|inside) (the )?(city of )?dallas(,? (texas|tx))?$", "", text)
        if text in ("count parks", "how many parks", "how many parks are there"):
            return Parks(op="count")
        if text == "parks":
            return Parks(op="parks")
        if match := re.fullmatch(r"parks (?:named|containing) ([\w '’-]{1,64})", text):
            return Parks(op="parks", name=match[1])
        if match := re.fullmatch(
            rf"libraries within {NUMBER} (?:mi|miles?) of (?:a park|any park|parks)", text
        ):
            return Nearby(op="libraries_near_parks", miles=number(match[1]))
        if match := re.fullmatch(
            rf"parks within {NUMBER} (?:mi|miles?) of (?:(?:a|the|my) )?(?:selected )?library",
            text,
        ):
            if question.library is None:
                raise ValueError("Select a library first.")
            return Around(op="parks_near_library", miles=number(match[1]), library=question.library)
        if match := re.fullmatch(
            rf"{NUMBER} (?:nearest|closest) libraries(?: to (?:(?:a|the|my) )?"
            r"(?:selected )?(?:map )?(?:point|location|pin|here))?", text
        ):
            if question.point is None:
                raise ValueError("Pick a point on the map first.")
            if "." in match[1]:
                raise ValueError("Enter a whole number of libraries.")
            return Nearest(op="nearest", point=question.point, limit=int(number(match[1])))
        raise ValueError("Unsupported question. Try a suggested query or 'parks named lake'.")
