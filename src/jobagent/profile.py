from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from pydantic import BaseModel, Field

from jobagent.config import DEFAULT_DB


ENGINEERING_DISCIPLINES = [
    "Software", "Mechanical", "Electrical", "Civil", "Chemical",
    "Aerospace", "Biomedical", "Environmental", "Industrial",
    "Materials", "Electronics", "Robotics", "Data", "Other",
]

DISCIPLINE_KEYWORDS: dict[str, list[str]] = {
    "Software": [
        "software", "developer", "engineer", "sde", "frontend", "backend",
        "full stack", "full-stack", "web developer", "devops", "sre",
        "node", "react", "python", "java", "javascript", "typescript",
        "django", "flask", "express", "mongodb", "sql", "aws", "docker",
        "kubernetes", "machine learning", "data science", "cloud",
    ],
    "Mechanical": [
        "mechanical", "cad", "solidworks", "autocad", "catia", "ansys",
        "fea", "cfd", "hvac", "thermodynamics", "manufacturing",
        "product design", "3d modeling", "gd&t", "cnc", "tooling",
    ],
    "Electrical": [
        "electrical", "circuit", "pcb", "embedded", "power systems",
        "vlsi", "vhdl", "verilog", "fpga", "plc", "scada",
        "control systems", "signal processing", "microcontroller",
    ],
    "Civil": [
        "civil", "structural", "geotechnical", "transportation",
        "surveying", "construction", "staad", "etabs", "revit",
        "autocad civil", "hydrology", "concrete", "steel design",
    ],
    "Chemical": [
        "chemical", "process engineering", "reaction engineering",
        "distillation", "aspen", "hysys", "petrochemical", "polymer",
        "pharmaceutical", "formulation", "quality control",
    ],
    "Aerospace": [
        "aerospace", "aeronautical", "avionics", "propulsion",
        "flight dynamics", "wind tunnel", "composites", "matlab",
        "simulink", "uav", "satellite", "orbital mechanics",
    ],
    "Biomedical": [
        "biomedical", "medical devices", "biomechanics", "bioinformatics",
        "clinical engineering", "tissue engineering", "prosthetics",
        "regulatory affairs", "fda", "iso 13485",
    ],
    "Environmental": [
        "environmental", "sustainability", "water treatment",
        "waste management", "eia", "pollution control", "remediation",
        "renewable energy", "solar", "wind energy", "green building",
    ],
    "Industrial": [
        "industrial", "operations research", "supply chain", "lean",
        "six sigma", "quality engineering", "ergonomics", "logistics",
        "manufacturing engineering", "process improvement",
    ],
    "Materials": [
        "materials", "metallurgy", "composites", "ceramics",
        "nanotechnology", "corrosion", "failure analysis",
        "material testing", "characterization",
    ],
    "Electronics": [
        "electronics", "telecommunication", "rf", "antenna",
        "analog", "digital", "iot", "sensor", "communication systems",
        "wireless", "5g", "networking",
    ],
    "Robotics": [
        "robotics", "automation", "ros", "computer vision",
        "motion planning", "mechatronics", "actuators", "lidar",
        "slam", "autonomous", "control theory",
    ],
    "Data": [
        "data engineer", "data analyst", "data scientist", "etl",
        "big data", "spark", "hadoop", "tableau", "power bi",
        "statistics", "analytics", "warehouse",
    ],
}


class UserProfile(BaseModel):
    engineering_discipline: str = "Software"
    skills: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    experience_level: str = "fresher"
    locations: list[str] = Field(default_factory=list)
    exclude_keywords: list[str] = Field(default_factory=lambda: [
        "paid training", "registration fee", "security deposit",
    ])

    def to_candidate_profile(self) -> str:
        skills_str = ", ".join(self.skills) if self.skills else "general engineering"
        roles_str = ", ".join(self.roles) if self.roles else "engineer"
        locations_str = ", ".join(self.locations) if self.locations else "anywhere"
        excludes_str = ", ".join(self.exclude_keywords) if self.exclude_keywords else "none"
        return (
            f"Candidate profile: {self.experience_level} in {self.engineering_discipline} engineering, "
            f"looking for {roles_str} roles. "
            f"Skills: {skills_str}. "
            f"Location: {locations_str}. "
            f"Exclude: {excludes_str}."
        )

    def to_search_queries(self) -> list[str]:
        queries = []
        discipline = self.engineering_discipline.lower()
        role_terms = self.roles or [f"{discipline} engineer"]
        location_terms = self.locations or ["remote"]
        level_terms = {
            "fresher": ["intern", "fresher", "entry level"],
            "0-1 years": ["junior", "entry level", "0-1 years"],
            "1-2 years": ["junior", "1-2 years"],
        }.get(self.experience_level, ["junior"])

        for role in role_terms[:3]:
            for level in level_terms[:2]:
                for loc in location_terms[:2]:
                    queries.append(f"{level} {role} {loc}".lower())

        if discipline != "software":
            queries.append(f"{discipline} engineering intern")
            queries.append(f"entry level {discipline} engineer")

        return queries[:12]

    def to_filter_config(self) -> dict:
        wanted_stack = [s.lower() for s in self.skills] if self.skills else []
        discipline_kw = DISCIPLINE_KEYWORDS.get(self.engineering_discipline, [])
        wanted_stack = list(set(wanted_stack + discipline_kw))

        wanted_locations = [loc.lower() for loc in self.locations] if self.locations else []
        exp_years = {
            "fresher": 3,
            "0-1 years": 3,
            "1-2 years": 4,
        }.get(self.experience_level, 3)
        exclude_patterns = [
            rf"\b{y}\+?\s*years" for y in range(exp_years, 11)
        ] + [kw.lower() for kw in self.exclude_keywords]

        return {
            "wanted_stack": wanted_stack,
            "wanted_locations": wanted_locations,
            "exclude_patterns": exclude_patterns,
        }


PROFILE_SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    data TEXT NOT NULL DEFAULT '{}'
);
"""


class ProfileStore:
    def __init__(self, db_path: Path = DEFAULT_DB):
        self.conn = sqlite3.connect(str(db_path))
        self.conn.execute(PROFILE_SCHEMA)
        self.conn.commit()

    def save(self, profile: UserProfile) -> None:
        self.conn.execute(
            "INSERT INTO profiles (id, data) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET data=excluded.data",
            (profile.model_dump_json(),),
        )
        self.conn.commit()

    def load(self) -> UserProfile | None:
        row = self.conn.execute("SELECT data FROM profiles WHERE id=1").fetchone()
        if row is None:
            return None
        return UserProfile.model_validate_json(row[0])

    def close(self) -> None:
        self.conn.close()


RESUME_EXTRACT_PROMPT = """Extract the candidate's profile from this resume text.

Resume:
{resume_text}

Extract: engineering discipline (one of: Software, Mechanical, Electrical, Civil, Chemical,
Aerospace, Biomedical, Environmental, Industrial, Materials, Electronics, Robotics, Data, Other),
skills (languages, frameworks, tools, techniques), preferred roles,
experience level (fresher, 0-1 years, 1-2 years, or more), and preferred locations."""


class ResumeProfile(BaseModel):
    """LLM structured output for resume parsing."""
    engineering_discipline: str = Field(description="Primary engineering discipline")
    skills: list[str] = Field(description="Technical skills, tools, frameworks mentioned")
    roles: list[str] = Field(description="Job roles the candidate is suited for")
    experience_level: str = Field(description="fresher, 0-1 years, 1-2 years, or N+ years")
    locations: list[str] = Field(description="Preferred work locations mentioned or inferred")


def parse_resume_text(text: str) -> UserProfile:
    from jobagent.llm import complete_structured
    prompt = RESUME_EXTRACT_PROMPT.format(resume_text=text[:3000])
    result = complete_structured(prompt, ResumeProfile)
    return UserProfile(
        engineering_discipline=result.engineering_discipline,
        skills=result.skills,
        roles=result.roles,
        experience_level=result.experience_level,
        locations=result.locations,
    )
