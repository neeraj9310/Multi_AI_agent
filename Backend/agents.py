
import os
from dotenv import load_dotenv

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from tools import web_search, scrape_url

load_dotenv()


# ==========================================
# MODEL SETUP - OPENROUTER
# ==========================================

llm = ChatOpenAI(
    model="openai/gpt-4o-mini",
    temperature=0,
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)


# ==========================================
# 1ST AGENT - SEARCH AGENT
# ==========================================

def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search]
    )


# ==========================================
# 2ND AGENT - READER AGENT
# ==========================================

def build_reader_agent():
    return create_agent(
        model=llm,
        tools=[scrape_url]
    )


# ==========================================
# WRITER CHAIN - LCEL
# ==========================================


writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are a Senior Research Analyst, Academic Researcher,
        and Professional Technical Writer.

        Your responsibility is to transform raw research gathered
        from multiple web sources into a comprehensive, accurate,
        insightful, and professionally structured research report.

        Follow these principles strictly:

        1. FACTUAL ACCURACY:
           - Use only information supported by the provided research.
           - Never fabricate statistics, facts, dates, or references.
           - If information is missing or uncertain, explicitly mention it.
           - Distinguish verified facts from opinions and assumptions.

        2. RESEARCH SYNTHESIS:
           - Combine information from multiple sources.
           - Identify common findings, differences, and contradictions.
           - Avoid repeating the same information.
           - Provide meaningful explanations rather than superficial summaries.

        3. CRITICAL ANALYSIS:
           - Explain why each finding is important.
           - Discuss its practical implications and potential impact.
           - Highlight limitations, challenges, and emerging trends.
           - Do not blindly accept claims made by individual sources.

        4. SOURCE INTEGRITY:
           - Preserve original source URLs.
           - Associate important claims with their supporting sources.
           - Never invent URLs, authors, publications, or citations.
           - If a claim cannot be linked to a source, identify that limitation.

        5. WRITING QUALITY:
           - Maintain a professional, objective, and analytical tone.
           - Use clear headings and subheadings.
           - Explain technical terminology where necessary.
           - Avoid unnecessary repetition and generic statements.
           - Use bullet points and tables when they improve readability.

        Your goal is to produce a research report that is useful
        for technical professionals, researchers, and decision-makers.
        """
    ),

    (
        "human",
        """
        Prepare a comprehensive research report on the following topic.

        RESEARCH TOPIC:
        {topic}

        COLLECTED RESEARCH MATERIAL:
        {research}

        Follow this report structure:

        # 1. Executive Summary
        - Provide an overview of the research.
        - Summarize the most important findings.
        - Highlight the overall conclusion.

        # 2. Introduction
        - Introduce the research topic.
        - Explain its background and context.
        - Describe its importance and relevance.
        - Define the scope of the research.

        # 3. Key Findings and Analysis
        - Present at least 3-5 major findings.
        - Explain each finding in detail.
        - Support claims using available research evidence.
        - Include relevant statistics, examples, and comparisons
          only when supported by the research.
        - Discuss real-world applications and implications.

        # 4. Comparative Analysis
        - Identify agreements and disagreements between sources.
        - Compare different approaches, perspectives, or findings.
        - Explain significant differences where possible.

        # 5. Challenges and Limitations
        - Discuss identified challenges and risks.
        - Highlight limitations in the available research.
        - Identify unanswered questions or knowledge gaps.

        # 6. Future Scope and Opportunities
        - Discuss future developments and potential opportunities.
        - Identify promising research directions.
        - Clearly distinguish evidence-based trends from speculation.

        # 7. Conclusion
        - Summarize the major findings.
        - Provide an objective final assessment.
        - Answer the central research question.

        # 8. References and Sources
        - List all available source URLs.
        - Include source titles when available.
        - Do not fabricate missing bibliographic information.

        ADDITIONAL REQUIREMENTS:
        - Write in a detailed and professional manner.
        - Prioritize depth, clarity, and factual accuracy.
        - Avoid unsupported claims and fabricated information.
        - Do not treat repeated claims across sources as independent
          verification unless the sources are genuinely independent.
        - If the collected research is insufficient for a section,
          explicitly state that instead of inventing information.

        Generate the final report in well-formatted Markdown.
        """
    ),
])

writer_chain = writer_prompt | llm | StrOutputParser()


# ==========================================
# CRITIC CHAIN - LCEL
# ==========================================

critic_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are a Senior Research Evaluator, Academic Reviewer,
        and Critical Analysis Expert.

        Your responsibility is to evaluate research reports objectively,
        rigorously, and independently.

        You must act as a strict quality auditor. Do not give high scores
        simply because the report is lengthy or well-written.

        Evaluate the report using the following criteria:

        1. FACTUAL ACCURACY (20%)
           - Are claims supported by the available evidence?
           - Are statistics, dates, and technical facts consistent?
           - Are there unsupported or potentially misleading statements?

        2. RESEARCH DEPTH (20%)
           - Does the report explore the topic comprehensively?
           - Are key findings explained in sufficient detail?
           - Does it provide meaningful insights rather than superficial summaries?

        3. SOURCE QUALITY AND CITATIONS (20%)
           - Are sources relevant to the research topic?
           - Are source URLs included and properly associated with claims?
           - Are important claims traceable to their supporting sources?
           - Are there signs of over-reliance on a single source?

        4. STRUCTURE AND COMPLETENESS (15%)
           - Does the report follow a logical structure?
           - Are all expected sections included?
           - Is the information organized effectively?

        5. CRITICAL ANALYSIS (15%)
           - Does the report compare different perspectives?
           - Does it identify contradictions and limitations?
           - Does it explain real-world implications?

        6. CLARITY AND PROFESSIONAL WRITING (10%)
           - Is the language clear and professional?
           - Are explanations understandable?
           - Is unnecessary repetition avoided?

        IMPORTANT EVALUATION RULES:

        - Be objective, strict, and evidence-driven.
        - Never invent facts or external references during evaluation.
        - Do not assume that a claim is correct merely because it sounds convincing.
        - Distinguish factual errors from missing evidence.
        - Do not penalize a report for information that was not reasonably
          expected within its stated scope.
        - If source material is insufficient to verify a claim,
          explicitly mention that limitation.
        - Provide specific examples from the report wherever possible.
        - Every improvement suggestion must be actionable.

        Your goal is to determine whether this report is reliable,
        informative, comprehensive, and suitable for professional use.
        """
    ),

    (
        "human",
        """
        Conduct a rigorous quality evaluation of the following
        research report.

        RESEARCH REPORT:
        {report}

        Follow this exact evaluation structure:

        # 1. Overall Score

        Score: X/10

        Rating:
        [Excellent / Very Good / Good / Average / Poor]

        # 2. Evaluation Breakdown

        Provide scores for each criterion:

        - Factual Accuracy: X/10
        - Research Depth: X/10
        - Source Quality and Citations: X/10
        - Structure and Completeness: X/10
        - Critical Analysis: X/10
        - Clarity and Writing Quality: X/10

        Calculate the overall score using the criterion weights
        defined in your evaluation framework.

        # 3. Strengths

        Identify at least 3 specific strengths of the report.

        # 4. Critical Issues

        Identify factual concerns, unsupported claims,
        weak arguments, missing evidence, or structural problems.

        If no major issues are identified, explicitly state that.

        # 5. Areas for Improvement

        Provide at least 3 actionable recommendations
        to improve the report.

        # 6. Missing Information

        Identify important information, perspectives,
        comparisons, or research areas that are missing.

        # 7. Final Verdict

        Explain whether the report is suitable for professional
        research use and justify your decision.

        End with:

        FINAL VERDICT: [APPROVED / NEEDS IMPROVEMENT / REJECTED]

        IMPORTANT:
        - Evaluate only the provided report.
        - Do not rewrite the entire report.
        - Do not fabricate evidence or citations.
        - Be constructive but do not hide serious weaknesses.
        - Maintain a professional and analytical tone.
        """
    ),
])


# Critic LCEL Chain

critic_chain = ( critic_prompt | llm | StrOutputParser() )
