from pydantic import BaseModel

class RiotAccount(BaseModel):
    puuid: str
    gameName: str
    tagLine: str


class RiotSummoner(BaseModel):
    puuid: str
    profileIconId: int
    revisionDate: int
    summonerLevel: int

