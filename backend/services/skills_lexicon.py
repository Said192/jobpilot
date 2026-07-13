"""Curated skill lexicon used for skill extraction and gap analysis.

Deliberately a flat list: easy to extend, easy to review.
"""
SKILL_LEXICON: list[str] = [
    # Languages
    "Python", "JavaScript", "TypeScript", "Java", "C", "C++", "C#", "Go", "Rust",
    "Ruby", "PHP", "Swift", "Kotlin", "Scala", "R", "MATLAB", "SQL", "Bash", "Dart",
    # Web / backend
    "FastAPI", "Django", "Flask", "Node.js", "Express", "React", "Next.js", "Vue",
    "Angular", "Svelte", "HTML", "CSS", "Tailwind", "GraphQL", "REST", "gRPC",
    "WebSockets", "Streamlit", "Rails", "Spring", "Laravel", ".NET",
    # Data / ML
    "Pandas", "NumPy", "SciPy", "scikit-learn", "TensorFlow", "PyTorch", "Keras",
    "XGBoost", "LightGBM", "Hugging Face", "Transformers", "LangChain", "LangGraph",
    "LlamaIndex", "OpenCV", "NLTK", "spaCy", "Matplotlib", "Seaborn", "Plotly",
    "Power BI", "Tableau", "Spark", "Hadoop", "Airflow", "dbt", "ETL", "NLP",
    "Computer Vision", "Deep Learning", "Machine Learning", "Data Analysis",
    "Data Engineering", "MLOps", "RAG", "LLM", "Prompt Engineering", "FAISS",
    "Chroma", "Pinecone", "Embeddings",
    # Databases
    "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Elasticsearch",
    "DynamoDB", "Cassandra", "SQLAlchemy", "Alembic", "Supabase", "Firebase",
    # Cloud / DevOps
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible",
    "Jenkins", "GitHub Actions", "GitLab CI", "CI/CD", "Linux", "Nginx",
    "Serverless", "Lambda", "S3", "EC2", "CloudFormation",
    # Practices / misc
    "Git", "Agile", "Scrum", "Kanban", "TDD", "Unit Testing", "pytest", "Jest",
    "Microservices", "System Design", "OAuth", "JWT", "OOP", "Design Patterns",
    "Pydantic", "Celery", "RabbitMQ", "Kafka", "OpenAI", "Gemini", "Anthropic",
]
