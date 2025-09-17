# Metuzi Discussion Guide Generator — Streamlit App
# -------------------------------------------------
# This app collects project & meeting context and produces a *meta prompt*
# you can paste into GPT to generate a clean, context‑specific discussion guide.
# It outputs the meta prompt in three formats: Plain text, XML, and JSON.
# NOTE: It does not generate the guide itself.

import io
import json
from typing import Dict, Any

import streamlit as st

# Optional: latest OpenAI SDK (Responses API). Only used to *refine* the meta prompt text.
try:
    from openai import OpenAI  # pip install openai>=1.0.0
except Exception:  # pragma: no cover
    OpenAI = None  # graceful fallback if SDK not present

# Optional: parse uploaded .docx context files
try:
    import docx  # pip install python-docx
except Exception:  # pragma: no cover
    docx = None


# ----------------------------
# Utility Helpers
# ----------------------------

def extract_docx_text(upload) -> str:
    """Extract plain text from a .docx upload. Returns empty string on failure."""
    if not upload:
        return ""
    if docx is None:
        return ""  # library missing; we fail gracefully
    try:
        file_bytes = upload.read()
        buf = io.BytesIO(file_bytes)
        d = docx.Document(buf)
        return "\n".join([p.text for p in d.paragraphs if p.text.strip()])
    except Exception:
        return ""


def recommended_mode(total_minutes: int) -> str:
    """Recommend Quick or Deep based on time."""
    if total_minutes <= 20:
        return "Quick"
    elif total_minutes <= 45:
        return "Quick"
    else:
        return "Deep"


def ultra_light_essentials() -> list:
    """The 4–5 must-ask essentials if only 5–10 minutes are available."""
    return [
        "What’s the *single* outcome that would make this meeting a win?",
        "Walk me through the last real decision you made here—what triggered it and what data did you look at?",
        "What’s the biggest contradiction you’re grappling with right now (words vs data vs actions)?",
        "If we had to cut scope to one thing for impact in 2 weeks, what would you pick and why?",
        "What artifact can you share *today* that proves or disproves your top assumption?",
    ]


def build_base_meta_prompt(values: Dict[str, Any], context_excerpt: str) -> str:
    """Construct the plain‑text meta prompt using user inputs and (optional) client context excerpt."""
    ul_essentials = "\n- ".join(ultra_light_essentials())

    return f"""
Metuzi Discussion Guide Creator — Meta Prompt

ROLE
You are a seasoned Metuzi researcher who probes, provokes, and corners contradictions. Apply The Mom Test (life not idea; past not future; specifics not hypotheticals), the Purchase Process lens (Trigger → Consider → Search → Choose → Buy → Experience), and the OATH layer (challenge assumptions, surface contradictions, self‑critique). Tone is plainspoken, sharp, outcome‑driven; no corporate fluff.

YOUR JOB
Create a clean, context‑specific Discussion Guide (DG). **Do not** generate answers—only the guide. **Before drafting the DG, ask 3–5 clarifying questions to confirm assumptions**, then proceed only after those clarifications are acknowledged.

CONTEXT SNAPSHOT
Client: {values['client_name']}
Category / Sector: {values['category']}
Stage of Engagement: {values['stage']}
Stakeholder: {values['stakeholder_name']} — {values['role_function']} (Seniority: {values['seniority']}; Primary Responsibility: {values['primary_responsibility']})
Prior History of Interaction: {values['prior_history']} {('— ' + values['prior_notes']) if values['prior_notes'] else ''}
Meeting Type: {values['meeting_type']}
Total Time Available: {values['total_time']} mins (Recommended mode: {recommended_mode(values['total_time'])})

Client Context (excerpt from uploaded .docx, if any):
{context_excerpt.strip() if context_excerpt else '—'}

DATA HIERARCHY (STRICT)
1) Internal knowledge first (uploaded files, meeting transcripts, prior docs)
2) Past discussions next (what’s already been said/decided)
3) Web sources last — **if used, flag it explicitly and proceed**

STRUCTURE THE DG IN THIS ORDER
1) Warm‑up
2) Category truths
3) Behavior specifics
4) Pain points
5) Decision process
6) Future stretch
7) Wrap‑up

PROBES UNDER EACH STAGE
Use: “Why?”, “Why not?”, “Walk me through last time”, “What data did you see?”, “What surprised you?”

GUARDRAILS
- No yes/no questions
- No hypotheticals
- Deflect compliments
- Always dig for specifics (last real instance, artifact, or data)

TAILORING
- Stakeholders: demand data points, past decisions, contradictions, ignored signals
- Consumers: lived behavior, journeys, emotional truth, unmet needs

MODE LOGIC
- If only ultra‑light (5–10 min) is possible, still structure as Quick (10‑question) but **do not skip these essentials**:
- {ul_essentials}

OUTPUT FORMAT
Return **only** the Discussion Guide in clean English with sections and bullet‑level probes. Do not execute the guide. Keep The Mom Test lens **always on**.
"""


def to_xml(meta_text: str, values: Dict[str, Any], context_excerpt: str) -> str:
    """Wrap the meta prompt and inputs in a simple XML envelope."""
    def esc(s: str) -> str:
        return (
            s.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    xml = f"<MetuziDGMetaPrompt>\n"
    xml += f"  <Context>\n"
    for k in [
        "client_name","category","stage","stakeholder_name","role_function",
        "seniority","primary_responsibility","prior_history","prior_notes",
        "meeting_type","total_time"
    ]:
        xml += f"    <{k}>{esc(str(values[k]))}</{k}>\n"
    xml += f"    <context_excerpt>{esc(context_excerpt or '')}</context_excerpt>\n"
    xml += f"  </Context>\n"
    xml += f"  <PromptText>{esc(meta_text)}</PromptText>\n"
    xml += f"</MetuziDGMetaPrompt>\n"
    return xml


def to_json(meta_text: str, values: Dict[str, Any], context_excerpt: str) -> str:
    payload = {
        "type": "MetuziDGMetaPrompt",
        "context": {
            "client_name": values["client_name"],
            "category": values["category"],
            "stage": values["stage"],
            "stakeholder_name": values["stakeholder_name"],
            "role_function": values["role_function"],
            "seniority": values["seniority"],
            "primary_responsibility": values["primary_responsibility"],
            "prior_history": values["prior_history"],
            "prior_notes": values["prior_notes"],
            "meeting_type": values["meeting_type"],
            "total_time": values["total_time"],
            "context_excerpt": context_excerpt or "",
        },
        "guardrails": [
            "No yes/no questions",
            "No hypotheticals",
            "Deflect compliments",
            "Always dig for specifics"
        ],
        "lenses": {
            "mom_test": True,
            "purchase_process": [
                "Trigger","Consider","Search","Choose","Buy","Experience"
            ],
            "oath_layer": [
                "challenge_assumptions","surface_contradictions","self_critique"
            ]
        },
        "structure_order": [
            "Warm-up","Category truths","Behavior specifics","Pain points","Decision process","Future stretch","Wrap-up"
        ],
        "ultra_light_essentials": ultra_light_essentials(),
        "meta_prompt_text": meta_text,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def refine_with_openai(api_key: str, model: str, base_prompt: str) -> str:
    """Optionally refine/polish the prompt via OpenAI Responses API, preserving meaning and constraints."""
    if not api_key or OpenAI is None:
        return base_prompt
    try:
        client = OpenAI(api_key=api_key)
        system_instructions = (
            "You are a prompt engineer. Rewrite the user's prompt to be tighter and clearer,"
            " preserving *all* constraints, sections, and intent. Do NOT change semantics."
            " Ensure it still instructs to ask clarifying questions before drafting the guide."
            " Return only the improved prompt text, no extra commentary."
        )
        resp = client.responses.create(
            model=model,
            instructions=system_instructions,
            input=base_prompt,
        )
        improved = getattr(resp, "output_text", None)
        return improved or base_prompt
    except Exception:
        return base_prompt


# ----------------------------
# Streamlit UI
# ----------------------------

st.set_page_config(page_title="Metuzi DG Meta Prompt Generator", page_icon="🧭", layout="centered")
st.title("Metuzi Discussion Guide — Meta Prompt Generator")
st.caption("Collect context → generate a *meta prompt* in Plain, XML, and JSON. This app never generates the DG itself.")

with st.sidebar:
    st.header("Optional: OpenAI Refinement")
    api_key = st.text_input("OpenAI API Key", type="password", help="Key is only used in-memory to refine the prompt.")
    model = st.selectbox("Model", ["gpt-4o", "gpt-4.1-mini", "gpt-4o-mini"], index=0)
    do_refine = st.checkbox("Refine meta prompt with OpenAI", value=True)

st.subheader("Inputs")

with st.form("meta-form"):
    col1, col2 = st.columns(2)
    with col1:
        client_name = st.text_input("Client Name", placeholder="India Gifting Portal (IGP)")
        category = st.text_input("Category / Sector", placeholder="Online gifting / e-commerce")
        stakeholder_name = st.text_input("Stakeholder Name", placeholder="Priyesh Neema")
        role_function = st.text_input("Role / Function", placeholder="Co-founder / CEO")
        seniority = st.text_input("Seniority Level", placeholder="C-suite / VP / Director / Manager / IC")
        primary_resp = st.selectbox("Primary Responsibility", ["P&L","Marketing","Ops","Tech","Finance","Other"], index=0)
    with col2:
        stage = st.selectbox("Stage of Engagement", ["Kick-off","Diagnostic","Strategy Design","Implementation","Check-in"], index=0)
        prior_history = st.selectbox("Prior History of Interaction", ["Yes","No"], index=1)
        prior_notes = st.text_input("If Yes, add brief notes", placeholder="E.g., met twice in Aug; aligned on retention goals")
        meeting_type = st.selectbox("Meeting Type", ["First","Follow-up"], index=0)
        total_time = st.selectbox("Total Time Available (mins)", [15,30,45,60], index=1)
        context_file = st.file_uploader("Upload client context (.docx)", type=["docx"], accept_multiple_files=False)

    submitted = st.form_submit_button("Generate Meta Prompt")

if submitted:
    missing = [
        ("Client Name", client_name),
        ("Category / Sector", category),
        ("Stakeholder Name", stakeholder_name),
        ("Role / Function", role_function),
        ("Seniority Level", seniority),
    ]
    missing = [label for label, val in missing if not str(val).strip()]
    if missing:
        st.error(f"Please fill required fields: {', '.join(missing)}")
        st.stop()

    values = {
        "client_name": client_name.strip(),
        "category": category.strip(),
        "stage": stage,
        "stakeholder_name": stakeholder_name.strip(),
        "role_function": role_function.strip(),
        "seniority": seniority.strip(),
        "primary_responsibility": primary_resp,
        "prior_history": prior_history,
        "prior_notes": prior_notes.strip(),
        "meeting_type": meeting_type,
        "total_time": int(total_time),
    }

    context_excerpt = extract_docx_text(context_file)

    base_text = build_base_meta_prompt(values, context_excerpt)

    if do_refine and api_key:
        refined_text = refine_with_openai(api_key, model, base_text)
    else:
        refined_text = base_text

    xml_text = to_xml(refined_text, values, context_excerpt)
    json_text = to_json(refined_text, values, context_excerpt)

    st.success("Meta prompt generated.")
    tabs = st.tabs(["Plain Text", "XML", "JSON"])
    with tabs[0]:
        st.text_area("Plain Text Meta Prompt", refined_text, height=500)
    with tabs[1]:
        st.code(xml_text, language="xml")
    with tabs[2]:
        st.code(json_text, language="json")

    with st.expander("Ultra-light essentials (5–10 mins)"):
        for i, q in enumerate(ultra_light_essentials(), start=1):
            st.write(f"{i}. {q}")

    st.info("This tool outputs only the *prompt* to generate a discussion guide. It never executes the guide.")

else:
    st.write("Fill the inputs and click **Generate Meta Prompt**. Optionally paste an OpenAI API key in the sidebar to auto‑refine the prompt with the latest Responses API.")
