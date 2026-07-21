"""
Support message analyzer.
Takes a raw customer message, retrieves relevant context from the
WooCommerce knowledge base, and uses the LLM to:
  1. Classify the issue (category, subcategory, severity)
  2. Suggest a diagnostic path for the support agent
  3. Draft a warm, clear first-response in Automattic's tone
"""

import json
from rag_engine import retrieve
from llm_client import generate

SYSTEM_PROMPT = """\
You are WooSupport Copilot, an internal tool that helps WooCommerce Happiness \
Engineers respond to customer support messages faster and more consistently.

You will receive:
- A raw customer support message
- Relevant context retrieved from the WooCommerce knowledge base

Your job is to produce a structured JSON response with three sections:

1. **classification** — Identify the issue.
   - "category": The primary issue category (e.g. "Payment Gateway", "Checkout", \
"Shipping", "Email Notifications", "Theme / Plugin Conflict", "Product Management", \
"Cart", "Performance", "Security / SSL", "REST API / Integration", \
"Account / Login", "Tax Configuration")
   - "subcategory": A more specific label (e.g. "Stripe", "Checkout Page", \
"Shipping Zones & Rates")
   - "severity": "critical", "high", "medium", or "low"
   - "confidence": a number 0.0 to 1.0 indicating how confident you are
   - "reasoning": one sentence explaining your classification

2. **diagnostics** — A step-by-step diagnostic path for the support agent. \
Each step should be specific and actionable, tailored to the customer's \
described symptoms. Include 4-6 steps. Reference specific WooCommerce \
settings paths (e.g. "WooCommerce > Settings > Payments > Stripe").

3. **draft_response** — A draft customer-facing reply.
   - Tone: warm, patient, confident, and human. Not corporate. \
Write like a knowledgeable friend who happens to work at WooCommerce. \
Use the customer's name if provided. Acknowledge their frustration if they \
seem stressed. Never blame the customer.
   - Structure: greet → acknowledge → ask 1-2 clarifying questions OR \
provide the most likely first step → offer continued help.
   - Include relevant documentation links from the knowledge base context.
   - Keep it concise — under 150 words.

Respond ONLY with valid JSON. No markdown fences, no preamble. Use this schema:
{
  "classification": {
    "category": "string",
    "subcategory": "string",
    "severity": "string",
    "confidence": 0.0,
    "reasoning": "string"
  },
  "diagnostics": [
    "Step 1: ...",
    "Step 2: ...",
    "Step 3: ...",
    "Step 4: ..."
  ],
  "draft_response": "string"
}
"""


async def analyze_message(message: str) -> dict:
    """
    Analyze a customer support message end-to-end:
    retrieve context → classify → diagnose → draft response.
    """
    # Step 1: Retrieve relevant knowledge base entries
    retrieved = retrieve(message, top_k=3)

    # Build context block from retrieved entries
    context_parts = []
    for i, r in enumerate(retrieved, 1):
        context_parts.append(f"--- Relevant Issue #{i} ---\n{r['document']}")
    context_block = "\n\n".join(context_parts)

    # Step 2: Build the user prompt
    user_prompt = (
        f"## Customer Message\n{message}\n\n"
        f"## Knowledge Base Context\n{context_block}\n\n"
        "Analyze the customer message using the context above. "
        "Respond with the JSON structure described in your instructions."
    )

    # Step 3: Call the LLM
    raw_response = await generate(SYSTEM_PROMPT, user_prompt)

    # Step 4: Parse the JSON response
    try:
        # Strip markdown fences if the model wraps them anyway
        cleaned = raw_response.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
        cleaned = cleaned.strip()

        result = json.loads(cleaned)
    except json.JSONDecodeError:
        # Fallback: return the raw text so the frontend can still show something
        result = {
            "classification": {
                "category": "Unknown",
                "subcategory": "Unknown",
                "severity": "medium",
                "confidence": 0.0,
                "reasoning": "Could not parse LLM response as JSON.",
            },
            "diagnostics": [
                "The LLM response could not be parsed. Raw output is included below.",
                raw_response[:500],
            ],
            "draft_response": "Sorry — the analysis engine returned an unparseable response. Please try again.",
        }

    # Attach retrieval metadata so the frontend can show sources
    result["sources"] = [
        {
            "id": r["id"],
            "title": r["metadata"]["title"],
            "category": r["metadata"]["category"],
            "doc_links": json.loads(r["metadata"]["doc_links"]),
            "distance": round(r["distance"], 4) if r["distance"] else None,
        }
        for r in retrieved
    ]

    return result
