import os

from dotenv import load_dotenv
from langchain_mistralai import ChatMistralAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
if not MISTRAL_API_KEY:
    raise ValueError(
        "MISTRAL_API_KEY is missing. Add it to Streamlit Cloud Secrets "
        "or your local .env file."
    )

# Keep the model configurable so the deployed model can be changed without
# editing application code.
MODEL_NAME = os.getenv("MISTRAL_MODEL", "mistral-small-latest")

llm = ChatMistralAI(
    model=MODEL_NAME,
    temperature=0,
    api_key=MISTRAL_API_KEY,
)

writer_prompt = ChatPromptTemplate.from_messages([
    ("system", """You are an expert research writer.
Create clear, structured, factual research reports using only the
research supplied. Do not invent sources, facts, or statistics."""),
    ("human", """Write a detailed research report on: {topic}

Research gathered:
{research}

Use these sections:
# Introduction
# Key Findings
# Conclusion
# Sources

Include at least three well-explained findings when the evidence supports
them. Clearly distinguish facts from interpretation and list source URLs."""),
])

critic_prompt = ChatPromptTemplate.from_messages([
    ("system", """You are a constructive, rigorous research critic.
Evaluate the report honestly and specifically."""),
    ("human", """Review this research report:

{report}

Return:
Score: X/10
Strengths:
- ...
Areas to Improve:
- ...
One line verdict:
..."""),
])

writer_chain = writer_prompt | llm | StrOutputParser()
critic_chain = critic_prompt | llm | StrOutputParser()
