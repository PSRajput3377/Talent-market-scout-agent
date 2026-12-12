import re


SKILL_ALIASES = {
    "python": "Python",
    "python programming": "Python",

    "sql": "SQL",
    "structured query language": "SQL",

    "excel": "Microsoft Excel",
    "ms excel": "Microsoft Excel",
    "microsoft excel": "Microsoft Excel",

    "powerbi": "Power BI",
    "power bi": "Power BI",
    "microsoft power bi": "Power BI",

    "tableau": "Tableau",

    "js": "JavaScript",
    "javascript": "JavaScript",

    "ts": "TypeScript",
    "typescript": "TypeScript",

    "react": "React",
    "react.js": "React",
    "reactjs": "React",

    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",

    "aws": "AWS",
    "amazon web services": "AWS",

    "gcp": "Google Cloud",
    "google cloud platform": "Google Cloud",
    "google cloud": "Google Cloud",

    "azure": "Microsoft Azure",
    "microsoft azure": "Microsoft Azure",

    "ml": "Machine Learning",
    "machine learning": "Machine Learning",

    "nlp": "Natural Language Processing",
    "natural language processing":
        "Natural Language Processing",

    "ci/cd": "CI/CD",
    "docker": "Docker",

    "k8s": "Kubernetes",
    "kubernetes": "Kubernetes",

    "git": "Git",
    "java": "Java",
    "c++": "C++",
    "c#": "C#",

    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",

    "mysql": "MySQL",
    "mongodb": "MongoDB",

    "data visualization": "Data Visualization",
    "data analysis": "Data Analysis",
    "statistical analysis": "Statistical Analysis",

    "etl": "ETL",
    "communication": "Communication",
    "problem solving": "Problem Solving",
    "analytics": "Analytics",
    "data analytics": "Data Analytics",
    "data science": "Data Science",

    "ai": "Artificial Intelligence",
    "artificial intelligence": "Artificial Intelligence",

    "backend": "Backend Development",
    "back-end": "Backend Development",
    "backend development": "Backend Development",

    "frontend": "Frontend Development",
    "front-end": "Frontend Development",
    "frontend development": "Frontend Development",

    "full stack": "Full-stack Development",
    "full-stack": "Full-stack Development",
    "fullstack": "Full-stack Development",
    "full-stack development": "Full-stack Development",

    "devops": "DevOps",
    "linux": "Linux",
    "reporting": "Reporting",

    "business intelligence": "Business Intelligence",
    "business analysis": "Business Analysis",
    "data quality": "Data Quality",

    "microservices": "Microservices",
    "rag": "RAG",
    "retrieval augmented generation": "RAG",
    "retrieval-augmented generation": "RAG",

    "llm": "Large Language Models",
    "llms": "Large Language Models",
    "large language model": "Large Language Models",
    "large language models": "Large Language Models",

    "genai": "Generative AI",
    "gen ai": "Generative AI",
    "generative ai": "Generative AI",

    "ai agent": "AI Agents",
    "ai agents": "AI Agents",

    "agentic ai": "Agentic AI",

    "mcp": "MCP",
    "model context protocol": "MCP",

    "automation": "Automation",
    "system design": "System Design",
    "data engineering": "Data Engineering",
    "cloud engineering": "Cloud Engineering",
    "observability": "Observability",

    "azure": "Microsoft Azure",
    "microsoft azure": "Microsoft Azure",
}


def normalize_skill(skill: str) -> str:

    cleaned = re.sub(
        r"\s+",
        " ",
        skill.strip(),
    )

    if not cleaned:
        return ""

    key = cleaned.casefold()

    return SKILL_ALIASES.get(
        key,
        cleaned,
    )