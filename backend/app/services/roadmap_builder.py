"""
RoadmapBuilder — generates a personalized, dependency-ordered learning roadmap.

Uses missing skills from the latest ResumeMatchResult for a (profile_id, role_id) pair,
applies a topological sort via SKILL_DEPENDENCIES, and generates structured tasks
with free learning resources.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app import db
from backend.app.models import (
    CandidateProfile,
    CareerRole,
    LearningRoadmap,
    ResumeMatchResult,
    RoadmapTask,
    Skill,
    SkillMatchDetail,
)

# Foundational skill dependency graph
SKILL_DEPENDENCIES: dict[str, list[str]] = {
    "React": ["JavaScript", "HTML", "CSS"],
    "Django": ["Python"],
    "Flask": ["Python"],
    "Machine Learning": ["Python", "Statistics", "NumPy", "Pandas"],
    "Deep Learning": ["Machine Learning", "Python"],
    "TensorFlow": ["Deep Learning", "Python"],
    "Docker": ["Linux", "Bash"],
    "Kubernetes": ["Docker"],
    "TypeScript": ["JavaScript"],
    "Redux": ["JavaScript", "React"],
    "Selenium": ["Python"],
    "Automation Testing": ["Manual Testing", "Selenium"],
    "Scikit-learn": ["Machine Learning", "Python"],
}

FREE_RESOURCES: dict[str, dict[str, str]] = {
    "Python": {"title": "Python Official Tutorial", "url": "https://docs.python.org/3/tutorial/"},
    "JavaScript": {"title": "MDN JavaScript Guide", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide"},
    "SQL": {"title": "SQLZoo", "url": "https://sqlzoo.net"},
    "React": {"title": "React Official Docs", "url": "https://react.dev/learn"},
    "HTML": {"title": "MDN HTML", "url": "https://developer.mozilla.org/en-US/docs/Learn/HTML"},
    "CSS": {"title": "MDN CSS", "url": "https://developer.mozilla.org/en-US/docs/Learn/CSS"},
    "Git": {"title": "Pro Git Book", "url": "https://git-scm.com/book/en/v2"},
    "Docker": {"title": "Docker Getting Started", "url": "https://docs.docker.com/get-started/"},
    "Linux": {"title": "Linux Command Line (TLDR)", "url": "https://tldr.sh"},
    "Machine Learning": {"title": "fast.ai", "url": "https://www.fast.ai"},
    "Statistics": {"title": "Khan Academy Statistics", "url": "https://www.khanacademy.org/math/statistics-probability"},
    "Data Visualization": {"title": "Matplotlib Tutorials", "url": "https://matplotlib.org/stable/tutorials/"},
    "default": {"title": "FreeCodeCamp", "url": "https://www.freecodecamp.org"},
}

# Skill-specific task templates
_SKILL_TASK_TEMPLATES: dict[str, dict[str, Any]] = {
    "Python": {
        "learning_path": "Start with Python basics: variables, control flow, functions, and OOP. Then progress to file I/O, error handling, and standard library modules.",
        "practical_exercise": "Write a command-line tool that reads a CSV file and outputs summary statistics.",
        "mini_project": "Build a simple task manager CLI app with file persistence.",
        "weeks": 3,
    },
    "JavaScript": {
        "learning_path": "Cover JS fundamentals: variables, functions, arrays, objects, DOM manipulation, and async programming (Promises, async/await).",
        "practical_exercise": "Create an interactive to-do list in the browser using vanilla JS.",
        "mini_project": "Build a weather dashboard that fetches data from a public API.",
        "weeks": 3,
    },
    "React": {
        "learning_path": "Learn React components, props, state, hooks (useState, useEffect), and routing with React Router.",
        "practical_exercise": "Build a component library with reusable Button, Input, and Card components.",
        "mini_project": "Create a movie search app with filtering and favorites using React hooks.",
        "weeks": 3,
    },
    "SQL": {
        "learning_path": "Master SELECT, JOIN, GROUP BY, subqueries, indexes, and basic schema design.",
        "practical_exercise": "Write queries against the Northwind sample database covering all major SQL clauses.",
        "mini_project": "Design and query a database schema for a library management system.",
        "weeks": 2,
    },
    "Git": {
        "learning_path": "Learn Git workflow: init, clone, commit, branch, merge, rebase, and remote operations (push, pull, PR).",
        "practical_exercise": "Create a repository, make commits on a feature branch, and merge it via a pull request.",
        "mini_project": "Contribute a small fix or documentation update to an open-source project.",
        "weeks": 1,
    },
    "Docker": {
        "learning_path": "Understand containers vs VMs, Docker images, Dockerfiles, volumes, networks, and docker-compose.",
        "practical_exercise": "Write a Dockerfile for a Python Flask app and run it locally.",
        "mini_project": "Containerize a multi-service app (web + database) using docker-compose.",
        "weeks": 2,
    },
    "Machine Learning": {
        "learning_path": "Cover the ML workflow: data preprocessing, feature engineering, model training, evaluation metrics, and cross-validation.",
        "practical_exercise": "Train and evaluate a classification model on the Iris dataset using scikit-learn.",
        "mini_project": "Build a house price predictor using regression on a Kaggle dataset.",
        "weeks": 4,
    },
    "HTML": {
        "learning_path": "Learn semantic HTML5 elements, forms, tables, media, and accessibility best practices.",
        "practical_exercise": "Re-create a Wikipedia article page using only semantic HTML.",
        "mini_project": "Build a personal portfolio page using only HTML.",
        "weeks": 1,
    },
    "CSS": {
        "learning_path": "Cover the box model, Flexbox, CSS Grid, responsive design with media queries, and CSS variables.",
        "practical_exercise": "Implement a responsive navigation bar and card layout using Flexbox.",
        "mini_project": "Style your HTML portfolio page to be fully responsive on mobile and desktop.",
        "weeks": 2,
    },
    "Linux": {
        "learning_path": "Learn filesystem navigation, file permissions, processes, shell scripting basics, and package management.",
        "practical_exercise": "Write a Bash script to automate log rotation and disk usage reporting.",
        "mini_project": "Set up a simple web server on a Linux VM and deploy a static site.",
        "weeks": 2,
    },
}

_DEFAULT_TASK_TEMPLATE = {
    "learning_path": "Study the fundamentals and core concepts. Work through official documentation and beginner tutorials.",
    "practical_exercise": "Complete a hands-on exercise from the official documentation or a reputable tutorial.",
    "mini_project": "Build a small project that demonstrates your understanding of the key concepts.",
    "weeks": 2,
}


def _topological_sort(skills: list[str]) -> list[str]:
    """Return skills in dependency order (prerequisites first).

    Skills whose prerequisites are not in the input list are still included;
    prerequisites that are absent in the list are skipped.
    """
    skill_set = set(skills)
    ordered: list[str] = []
    visited: set[str] = set()

    def visit(skill: str) -> None:
        if skill in visited:
            return
        visited.add(skill)
        for dep in SKILL_DEPENDENCIES.get(skill, []):
            if dep in skill_set:
                visit(dep)
        ordered.append(skill)

    for skill in skills:
        visit(skill)

    return ordered


class RoadmapBuilder:
    """Generate and persist a personalized learning roadmap."""

    @staticmethod
    def build_roadmap(profile_id: int, role_id: int) -> dict[str, Any]:
        """
        Generate a personalized roadmap for missing skills.

        1. Get missing skills from latest ResumeMatchResult for (profile_id, role_id).
           If no match result exists, return empty roadmap.
        2. Sort skills topologically using SKILL_DEPENDENCIES.
        3. For each skill, generate a RoadmapTask entry.
        4. Generate weekly action plan: 3-5 tasks per week.
        5. Store in learning_roadmaps and roadmap_tasks tables (upsert).
        6. Return structured roadmap dict.
        """
        # Get latest match result
        match_result: ResumeMatchResult | None = (
            db.session.query(ResumeMatchResult)
            .filter_by(profile_id=profile_id, role_id=role_id)
            .order_by(ResumeMatchResult.computed_at.desc())
            .first()
        )

        if match_result is None:
            return {
                "profile_id": profile_id,
                "role_id": role_id,
                "roadmap_id": None,
                "tasks": [],
                "weekly_plan": {},
                "total_weeks": 0,
                "notice": "No match analysis found. Run match analysis first.",
            }

        # Collect missing skills from match details
        missing_skill_ids: list[int] = [
            detail.skill_id
            for detail in match_result.skill_match_details
            if detail.match_type == "Missing"
        ]

        if not missing_skill_ids:
            # Find or create roadmap with no tasks
            roadmap = RoadmapBuilder._upsert_roadmap(profile_id, role_id)
            # Remove all old tasks since nothing is missing
            for task in list(roadmap.tasks):
                db.session.delete(task)
            db.session.commit()
            return {
                "profile_id": profile_id,
                "role_id": role_id,
                "roadmap_id": roadmap.roadmap_id,
                "tasks": [],
                "weekly_plan": {},
                "total_weeks": 0,
                "notice": "Great news! You already have all required skills for this role.",
            }

        # Fetch skill names
        skills_map: dict[int, Skill] = {
            skill.skill_id: skill
            for skill in db.session.query(Skill).filter(Skill.skill_id.in_(missing_skill_ids)).all()
        }
        missing_skill_names = [
            skills_map[sid].skill_name for sid in missing_skill_ids if sid in skills_map
        ]

        # Topological sort
        ordered_skills = _topological_sort(missing_skill_names)

        # Assign weeks: 3-5 tasks per week
        TASKS_PER_WEEK = 4
        week_number = 1
        week_task_count = 0
        skill_week_map: dict[str, int] = {}

        for skill_name in ordered_skills:
            skill_week_map[skill_name] = week_number
            week_task_count += 1
            if week_task_count >= TASKS_PER_WEEK:
                week_number += 1
                week_task_count = 0

        # Upsert roadmap record
        roadmap = RoadmapBuilder._upsert_roadmap(profile_id, role_id)

        # Remove all old tasks to regenerate fresh
        for task in list(roadmap.tasks):
            db.session.delete(task)
        db.session.flush()

        # Create tasks
        tasks_data: list[dict[str, Any]] = []
        name_to_id = {v.skill_name: k for k, v in skills_map.items()}

        for skill_name in ordered_skills:
            template = _SKILL_TASK_TEMPLATES.get(skill_name, _DEFAULT_TASK_TEMPLATE)
            resource = FREE_RESOURCES.get(skill_name, FREE_RESOURCES["default"])
            week_num = skill_week_map[skill_name]
            skill_id = name_to_id.get(skill_name)

            description = (
                f"Learn {skill_name}: {template['learning_path']} "
                f"Exercise: {template['practical_exercise']} "
                f"Mini-project: {template['mini_project']}"
            )

            task = RoadmapTask(
                roadmap_id=roadmap.roadmap_id,
                skill_id=skill_id,
                week_number=week_num,
                task_description=description,
                resource_title=resource["title"],
                resource_url=resource["url"],
                resource_is_free=True,
                is_completed=False,
            )
            db.session.add(task)
            db.session.flush()

            tasks_data.append({
                "task_id": task.task_id,
                "skill_name": skill_name,
                "week_number": week_num,
                "task_description": description,
                "resource_title": resource["title"],
                "resource_url": resource["url"],
                "resource_is_free": True,
                "is_completed": False,
                "completed_at": None,
            })

        db.session.commit()

        # Group by week
        weekly_plan: dict[str, list[dict]] = {}
        for task_dict in tasks_data:
            wk = str(task_dict["week_number"])
            weekly_plan.setdefault(wk, []).append(task_dict)

        total_weeks = max((t["week_number"] for t in tasks_data), default=0)

        return {
            "profile_id": profile_id,
            "role_id": role_id,
            "roadmap_id": roadmap.roadmap_id,
            "tasks": tasks_data,
            "weekly_plan": weekly_plan,
            "total_weeks": total_weeks,
            "notice": None,
        }

    @staticmethod
    def _upsert_roadmap(profile_id: int, role_id: int) -> LearningRoadmap:
        """Find or create a LearningRoadmap for profile+role."""
        roadmap = (
            db.session.query(LearningRoadmap)
            .filter_by(profile_id=profile_id, role_id=role_id)
            .first()
        )
        if roadmap is None:
            roadmap = LearningRoadmap(
                profile_id=profile_id,
                role_id=role_id,
                created_at=datetime.utcnow(),
            )
            db.session.add(roadmap)
            db.session.flush()
        return roadmap
