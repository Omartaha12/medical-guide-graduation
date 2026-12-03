"""
app.py  –  Graduation Project Web Application: Medical Guide (Tanta, Egypt)
==========================================================================
Interactive clinical decision-support interface built with Streamlit and scikit-learn.

Features:
  - Top Disclaimer Banner: Demo version note (public dataset, guidance only).
  - Bilingual interface (Arabic / English).
  - Safety Alert interception for self-harm / crisis.
  - Psychiatry out-of-scope redirection.
  - Conversational Follow-Up Questions (Yes/No buttons) when < 3 concepts detected.
    * Answered questions are persisted so they do not repeat.
    * Denied symptoms are tracked and excluded from future questions.
    * Yes/No answers update the prediction via on_click callbacks.
  - Top-3 candidate diseases with discrete Confidence Level badges (High / Medium / Low).
  - Specialty and Multi-tier Urgency assessment.
  - Disease Description & 4 Precautions expander.
  - Recommended Tanta doctors/hospitals (Emergency departments first if Emergency).
  - Permanent medical disclaimer.
  - Start Over button clears the entire case safely.
"""

import os
import sys

# Ensure src is accessible
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

import streamlit as st
from predict import predict_case

# ── Page Configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Medical Guide – دليلك الطبي (طنطا)",
    page_icon="🏥",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ── Session State Initialization ──────────────────────────────────────────────
# All keys are initialised here so the rest of the code can assume they exist.

def _init_state():
    """Sets default values for every session state key used by this app."""
    defaults = {
        # User input tracking
        "last_query": "",            # Raw text of the last analysis run
        # Follow-up question tracking
        "confirmed_symptoms": [],    # Symptoms the user confirmed via Yes
        "denied_symptoms": set(),    # Symptoms the user denied via No
        "answered_questions": set(), # All symptom keys already shown+answered
        # Control flags
        "trigger_analysis": False,   # Forces a re-run after a button callback
        "case_active": False,        # True while a case is in progress
        # Cached result from the last predict_case call
        "cached_result": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

_init_state()


# ── Helper: clear all case state ─────────────────────────────────────────────

def _clear_case():
    """Resets all case-related session state. Called on Start Over or new input."""
    st.session_state.confirmed_symptoms  = []
    st.session_state.denied_symptoms     = set()
    st.session_state.answered_questions  = set()
    st.session_state.trigger_analysis    = False
    st.session_state.case_active         = False
    st.session_state.cached_result       = None


# ── Follow-up Question Callbacks ──────────────────────────────────────────────
# These are called BEFORE Streamlit reruns the script, so they safely mutate
# session_state before any rendering code sees it.

def _on_yes_click(symptom: str):
    """User confirmed the symptom is present."""
    if symptom not in st.session_state.confirmed_symptoms:
        st.session_state.confirmed_symptoms.append(symptom)
    st.session_state.answered_questions.add(symptom)
    st.session_state.trigger_analysis = True


def _on_no_click(symptom: str):
    """User denied the symptom is present."""
    st.session_state.denied_symptoms.add(symptom)
    st.session_state.answered_questions.add(symptom)
    st.session_state.trigger_analysis = True


def _on_reset_click():
    """Clears the text box and all case state on Reset / Start Over.
    Running inside on_click means the widget key can safely be set.
    """
    st.session_state["symptom_text_box"] = ""
    _clear_case()
    st.session_state.last_query = ""


def _on_example_click(text_val: str):
    """Loads an example into the text box and triggers analysis.
    Running inside on_click means the widget key can safely be set.
    """
    st.session_state["symptom_text_box"] = text_val
    _clear_case()
    st.session_state.last_query = text_val
    st.session_state.trigger_analysis = True


# ── Custom CSS Styles ─────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Global Container */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    /* Top Demo Banner */
    .demo-banner {
        background-color: #fff8e1;
        border: 1px solid #ffe082;
        border-right: 6px solid #ffa000;
        padding: 12px 18px;
        border-radius: 8px;
        color: #795548;
        font-size: 0.92rem;
        margin-bottom: 20px;
    }

    /* Safety Alert Box */
    .safety-alert-box {
        background-color: #ffebee;
        border: 2px solid #ef5350;
        border-right: 8px solid #c62828;
        padding: 18px 22px;
        border-radius: 10px;
        color: #b71c1c;
        margin: 18px 0;
        box-shadow: 0 4px 12px rgba(198, 40, 40, 0.12);
    }

    /* Emergency Alert Box */
    .emergency-alert-box {
        background-color: #fbe9e7;
        border: 2px solid #ff7043;
        border-right: 8px solid #d84315;
        padding: 16px 20px;
        border-radius: 10px;
        color: #bf360c;
        margin: 18px 0;
        box-shadow: 0 4px 10px rgba(216, 67, 21, 0.1);
    }

    /* Card styling */
    .metric-card {
        background-color: #ffffff;
        border-radius: 10px;
        padding: 18px 22px;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
        border: 1px solid #e2e8f0;
        margin-bottom: 16px;
    }

    .doctor-card {
        background: #f8fafc;
        border-radius: 9px;
        padding: 16px;
        margin-bottom: 12px;
        border-right: 5px solid #0284c7;
        border: 1px solid #e2e8f0;
        border-right-width: 5px;
    }

    /* Confidence Badges */
    .badge-conf-high {
        background-color: #dcfce7;
        color: #15803d;
        padding: 4px 12px;
        border-radius: 14px;
        font-weight: 700;
        font-size: 0.88rem;
        border: 1px solid #86efac;
    }
    .badge-conf-medium {
        background-color: #fef3c7;
        color: #b45309;
        padding: 4px 12px;
        border-radius: 14px;
        font-weight: 700;
        font-size: 0.88rem;
        border: 1px solid #fde68a;
    }
    .badge-conf-low {
        background-color: #f1f5f9;
        color: #475569;
        padding: 4px 12px;
        border-radius: 14px;
        font-weight: 700;
        font-size: 0.88rem;
        border: 1px solid #cbd5e1;
    }

    /* Urgency Badges */
    .badge-urg-emergency {
        background-color: #ef4444;
        color: #ffffff;
        padding: 5px 14px;
        border-radius: 16px;
        font-weight: 700;
        font-size: 0.95rem;
        letter-spacing: 0.3px;
    }
    .badge-urg-important {
        background-color: #f97316;
        color: #ffffff;
        padding: 5px 14px;
        border-radius: 16px;
        font-weight: 700;
        font-size: 0.95rem;
    }
    .badge-urg-normal {
        background-color: #0ea5e9;
        color: #ffffff;
        padding: 5px 14px;
        border-radius: 16px;
        font-weight: 700;
        font-size: 0.95rem;
    }

    .badge-sample {
        background-color: #fff1f2;
        color: #be123c;
        border: 1px solid #fecdd3;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: bold;
        display: inline-block;
        margin-top: 4px;
    }

    .badge-verified {
        background-color: #ecfdf5;
        color: #047857;
        border: 1px solid #a7f3d0;
        padding: 3px 10px;
        border-radius: 12px;
        font-size: 0.78rem;
        font-weight: bold;
        display: inline-block;
        margin-top: 4px;
    }

    .maps-link-tag {
        display: inline-block;
        color: #0284c7;
        font-weight: 600;
        font-size: 0.85rem;
        margin-top: 6px;
        text-decoration: none;
    }
    .maps-link-tag:hover {
        text-decoration: underline;
    }

    /* Bottom Disclaimer */
    .bottom-disclaimer {
        background-color: #f8fafc;
        border-top: 2px solid #cbd5e1;
        padding: 14px 18px;
        font-size: 0.86rem;
        color: #64748b;
        margin-top: 30px;
        border-radius: 4px;
    }

    /* Answered question row style */
    .answered-row {
        color: #94a3b8;
        font-style: italic;
        font-size: 0.88rem;
        margin: 2px 0;
    }
</style>
""", unsafe_allow_html=True)

# ── 1. Top Banner ─────────────────────────────────────────────────────────────
st.markdown("""
<div class="demo-banner">
    ⚠️ <strong>نسخة تجريبية لمشروع التخرج:</strong> هذا النظام مُدرّب على بيانات قياسية عامة، ولم تتم مراجعته واعتماده سريرياً من قِبل أطباء بعد. يُستخدم للاسترشاد والتوجيه الطبي فقط.<br>
    <em>Demo version: Trained on a public synthetic dataset, not validated by doctors. For general guidance and educational decision-support only.</em>
</div>
""", unsafe_allow_html=True)

# ── App Title & Header ────────────────────────────────────────────────────────
st.markdown("# 🏥 Medical Guide – دليلك الطبي")
st.markdown("##### التوجيه الطبي الذكي وترشيح الأطباء والمستشفيات — طنطا، مصر")
st.caption("AI-Powered Medical Guidance & Doctor Directory — Tanta, Egypt")
st.markdown("---")

# ── 2. User Input Section ─────────────────────────────────────────────────────
st.markdown("### 📝 صف أعراضك الصحية / Describe Your Symptoms")
st.caption("اكتب ما تشعر به بالعامية المصرية أو الفصحى أو الإنجليزية (مثال: عندي حرقان في فم المعدة وحموضة وترجيع بعد الأكل)")

user_input = st.text_area(
    label="Symptoms Input",
    placeholder="اكتب الأعراض هنا... / Type symptoms here...",
    height=120,
    key="symptom_text_box",
    label_visibility="collapsed"
)

# ── Text-change detection: if the user typed new text, clear the old case ─────
current_text = user_input.strip()
if current_text != st.session_state.last_query:
    # New input — discard all state from the previous case
    _clear_case()
    st.session_state.last_query = current_text

# ── Main action buttons ───────────────────────────────────────────────────────
col_btn1, col_btn2, col_btn3 = st.columns([3, 1, 1])
with col_btn1:
    submit_clicked = st.button(
        "🔍 تحليل وتوجيه طبي / Analyze & Guide",
        use_container_width=True,
        type="primary",
        key="analyze_btn"
    )
with col_btn2:
    # on_click runs before widget instantiation — safe to set widget state there
    st.button(
        "🔄 مسح / Reset",
        use_container_width=True,
        key="reset_btn",
        on_click=_on_reset_click
    )
with col_btn3:
    st.button(
        "🆕 حالة جديدة / Start Over",
        use_container_width=True,
        key="start_over_btn",
        disabled=not st.session_state.case_active,
        on_click=_on_reset_click
    )

# ── Quick Example Buttons ─────────────────────────────────────────────────────
with st.expander("💡 أمثلة سريعة للتجربة / Quick Clinical Examples"):
    ex_cols = st.columns(3)
    examples = [
        ("🫀 ألم بالصدر وعرق", "الم شديد وضغط في صدري مع عرق بارد وتنميل في دراعي الشمال"),
        ("👶 حمى طفل رضيع",   "طفلي الصغير عنده سخونية شديدة وكحة ورشح ومش بيرضع"),
        ("🤢 حموضة ومعدة",     "وجع شديد في فم المعدة وحموضة وحرقان مستمر بعد الاكل وترجيع"),
        ("🤕 صداع وتنميل",     "عندي صداع شديد ينبض في جانب واحد مع غثيان وزغللة في العين"),
        ("🦴 ألم مفاصل",       "وجع شديد في مفاصلي وتورم في الركبتين وتيبس في الصباح"),
        ("🧠 اكتئاب ويأس",     "أشعر بحزن شديد واكتئاب ويأس من الحياة منذ شهر"),
    ]
    for idx, (lbl, text_val) in enumerate(examples):
        # Use on_click so the widget state is set before the text_area is re-created
        ex_cols[idx % 3].button(
            lbl,
            key=f"ex_{idx}",
            use_container_width=True,
            on_click=_on_example_click,
            args=(text_val,)
        )

# ── Determine whether to run analysis ────────────────────────────────────────
# We run when:
#   a) The Analyze button was clicked, OR
#   b) A Yes/No callback set trigger_analysis=True, OR
#   c) A case is already active (so we can re-render its current state after
#      any rerun that didn't come from a button, e.g., window resize)

# IMPORTANT: capture the trigger flag BEFORE clearing it, so need_predict
# can use it to decide whether predict_case must be re-called.
was_triggered_by_followup = st.session_state.trigger_analysis

should_run = submit_clicked or was_triggered_by_followup or st.session_state.case_active

# Consume the trigger flag — it was only needed to request one re-run
st.session_state.trigger_analysis = False

# ── 3. Pipeline Execution & Display ───────────────────────────────────────────
if should_run and current_text:

    # Only call predict_case when there is new work to do:
    #   - Fresh analysis (Analyze button clicked), or
    #   - A follow-up Yes/No answer arrived (was_triggered_by_followup), or
    #   - No cached result exists yet (first run after a text change)
    need_predict = submit_clicked or was_triggered_by_followup or (st.session_state.cached_result is None)

    if need_predict:
        with st.spinner("جارٍ معالجة الأعراض والتقييم السريري..."):
            result = predict_case(
                text=current_text,
                confirmed_symptoms=list(st.session_state.confirmed_symptoms),
                denied_symptoms=list(st.session_state.denied_symptoms)
            )
        # Cache the result and mark the case as active
        st.session_state.cached_result = result
        st.session_state.case_active   = True
    else:
        # Re-render from cache (no new prediction needed)
        result = st.session_state.cached_result

    status = result.get("status")

    # ── CASE A: Safety Alert (Self-Harm / Suicidal Ideation) ───────────────────
    # NEVER bypass or weaken — always first priority
    if status == "safety_alert":
        st.markdown(f"""
        <div class="safety-alert-box">
            <h3>🚨 تنبيه أمان نفسي عاجل / URGENT SAFETY ALERT</h3>
            <p style="font-size:1.05rem; line-height:1.7;">
                إذا كنت تمر بأزمة نفسية صعبة أو تشعر برغبة في إيذاء نفسك أو إنهاء حياتك، يُرجى العلم أن حياتك غالية جداً وأن هناك من يرغب في مساعدتك دائماً.<br>
                <strong>توجّه فوراً إلى أقرب قسم طوارئ في مستشفى</strong> أو تواصل مع شخص مقرب تثق به في هذه اللحظة.<br><br>
                📞 <strong>الخط الساخن للأمانة العامة للصحة النفسية (وزارة الصحة المصرية):</strong><br>
                <strong style="font-size:1.25rem; color:#b71c1c;">16328</strong><br>
                🚑 <strong>رقم الإسعاف المصري:</strong> 123
            </p>
            <hr style="border-color:#ef5350;">
            <p style="font-size:0.95rem; font-style:italic;">
                If you are experiencing suicidal thoughts or distress, please seek immediate emergency care or call the Egyptian Mental Health Hotline (16328) / Ambulance (123). You are not alone.
            </p>
        </div>
        """, unsafe_allow_html=True)
        st.stop()

    # ── CASE B: Figurative Safe Idiom ─────────────────────────────────────────
    if status == "figurative_reassurance":
        st.info(result.get("reassurance_message"))
        st.stop()

    # ── CASE C: Psychiatry Out of Scope ───────────────────────────────────────
    if status == "psychiatry_out_of_scope":
        st.warning(result.get("psychiatry_message"))
        st.markdown("### 👨‍⚕️ عيادات وأطباء الطب النفسي في طنطا / Recommended Psychiatrists in Tanta")
        docs = result.get("doctors", [])
        if docs:
            for d in docs:
                badge = '<span class="badge-sample">⚠️ بيانات تجريبية / Sample Data</span>' if d.get("is_sample") else '<span class="badge-verified">✓ Verified Facility / جهة طبية موثقة</span>'
                maps_url = d.get("google_maps_url") or f"https://www.google.com/maps/search/?api=1&query={d.get('name', '')}+{d.get('address', 'طنطا')}"
                st.markdown(f"""
                <div class="doctor-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <strong>{d['name']}</strong> — <span style="color:#0284c7;">{d['specialty']}</span>
                        {badge}
                    </div>
                    🏥 {d['hospital_or_clinic']} | 📍 {d['address']}<br>
                    📞 هاتف: <strong>{d['phone']}</strong> | ⭐ التقييم: {d['rating']} / 5.0<br>
                    <a href="{maps_url}" target="_blank" class="maps-link-tag">🗺️ اتجاهات خرائط جوجل / Google Maps Directions ↗</a>
                </div>
                """, unsafe_allow_html=True)
        st.stop()

    # ── CASE D: Emergency Red Flag Interception ───────────────────────────────
    # Emergency alerts are NEVER delayed by follow-up questions
    if status == "emergency_alert":
        st.markdown(f"""
        <div class="emergency-alert-box">
            <h2 style="color:#bf360c; margin-top:0;">🚨 تنبيه طوارئ فوري / IMMEDIATE MEDICAL EMERGENCY</h2>
            <p style="font-size:1.1rem; font-weight:bold; line-height:1.6;">
                تشير الأعراض المدخلة إلى علامة خطر حرجة تتطلب تدخلاً طبياً عاجلاً بدون تأخير!
            </p>
            <p style="font-size:1rem;">
                🚑 يُرجى الاتصال بالإسعاف فوراً: <strong>123</strong><br>
                أو التوجه فوراً لأقرب قسم طوارئ واستقبال بمستشفى عام أو جامعي.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("### 🏥 مستشفيات وأقسام الطوارئ المتاحة في طنطا فوراً:")
        for doc in result.get("doctors", []):
            badge = '<span class="badge-sample">⚠️ بيانات تجريبية / Sample Data</span>' if doc.get("is_sample") else '<span class="badge-verified">✓ Verified Facility / جهة طبية موثقة</span>'
            maps_url = doc.get("google_maps_url") or f"https://www.google.com/maps/search/?api=1&query={doc.get('name', '')}+{doc.get('address', 'طنطا')}"
            st.markdown(f"""
            <div class="doctor-card" style="border-right-color:#dc2626; background:#fff1f2;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <strong style="font-size:1.1rem; color:#991b1b;">🏥 {doc['hospital_or_clinic']}</strong>
                    {badge}
                </div>
                👨‍⚕️ المسؤول / القسم: {doc['name']} ({doc['specialty']})<br>
                📍 العنوان: {doc['address']}<br>
                📞 هاتف الطوارئ: <strong style="font-size:1.15rem; color:#b91c1c;">{doc['phone']}</strong><br>
                <a href="{maps_url}" target="_blank" class="maps-link-tag" style="color:#dc2626;">🗺️ اتجاهات خرائط جوجل / Google Maps Directions ↗</a>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")
        st.markdown(f"<div class='bottom-disclaimer'>{result['disclaimer']}</div>", unsafe_allow_html=True)
        st.stop()

    # ── CASE E: More Symptoms Needed (< 3 Concepts) ───────────────────────────
    if status == "more_symptoms_needed":
        st.warning("⚠️ **لم يتم تحديد أعراض كافية (تم التعرف على أقل من 3 أعراض مستقلة).**")
        syms_detected = result.get("extracted_symptoms", [])
        if syms_detected:
            st.markdown(f"الأعراض المكتشفة حتى الآن: `{', '.join(syms_detected)}`")

        # Show which symptoms have been answered (for user transparency)
        if st.session_state.confirmed_symptoms:
            st.success(f"✅ أعراض مؤكدة: `{', '.join(st.session_state.confirmed_symptoms)}`")
        if st.session_state.denied_symptoms:
            st.info(f"❌ أعراض منفية: `{', '.join(sorted(st.session_state.denied_symptoms))}`")

        follow_ups = result.get("follow_up_questions", [])

        # Filter out questions already answered in this session
        pending_questions = [
            q for q in follow_ups
            if q["symptom"] not in st.session_state.answered_questions
        ]

        if pending_questions:
            st.markdown("#### 💬 يُرجى الإجابة على الأسئلة التالية لتحديد التوجيه بدقة:")
            st.caption("الضغط على 'نعم' سيضيف العرض تلقائياً لإعادة التحليل السريري — 'لا' يُستبعد العرض ويُعيد التقييم")

            for i, q in enumerate(pending_questions):
                symptom_key = q["symptom"]
                q_col1, q_col2, q_col3 = st.columns([4, 1, 1])
                with q_col1:
                    st.markdown(
                        f"**{i+1}. {q['question_ar']}**<br>"
                        f"<small style='color:#64748b;'>{q['question_en']}</small>",
                        unsafe_allow_html=True
                    )
                with q_col2:
                    # Use on_click so the callback runs before the next rerun renders UI
                    st.button(
                        "نعم / Yes",
                        key=f"yes_{symptom_key}_{i}",
                        use_container_width=True,
                        on_click=_on_yes_click,
                        args=(symptom_key,)
                    )
                with q_col3:
                    st.button(
                        "لا / No",
                        key=f"no_{symptom_key}_{i}",
                        use_container_width=True,
                        on_click=_on_no_click,
                        args=(symptom_key,)
                    )
        else:
            # All available follow-up questions have been answered
            # but we still don't have 3 concepts — inform the user
            st.info(
                "📋 تم الإجابة على جميع الأسئلة المتاحة. "
                "يرجى إدخال وصف أكثر تفصيلاً للأعراض في مربع النص أعلاه للحصول على توجيه أدق."
            )

        st.markdown("---")
        st.markdown(f"<div class='bottom-disclaimer'>{result['disclaimer']}</div>", unsafe_allow_html=True)
        st.stop()

    # ── CASE F: Full Diagnostic & Guidance Results (>= 3 Concepts) ────────────
    if status == "success":
        st.markdown("## 📋 نتائج التوجيه الطبي / Clinical Guidance Results")

        # Show which follow-up answers contributed (transparency)
        if st.session_state.confirmed_symptoms:
            st.success(f"✅ أعراض مؤكدة من الأسئلة: `{', '.join(st.session_state.confirmed_symptoms)}`")

        # Urgency & Specialty Badges
        urg = result["urgency"]
        urg_badge = "badge-urg-normal"
        urg_icon  = "🟢"
        if urg == "Emergency":
            urg_badge = "badge-urg-emergency"
            urg_icon  = "🚨"
        elif urg == "Important":
            urg_badge = "badge-urg-important"
            urg_icon  = "🟠"

        conf = result["confidence_level"]
        conf_badge = "badge-conf-low"
        if conf == "High":
            conf_badge = "badge-conf-high"
        elif conf == "Medium":
            conf_badge = "badge-conf-medium"

        # Overview Metric Card
        st.markdown(f"""
        <div class="metric-card">
            <table style="width:100%; border-collapse:collapse; font-size:1.02rem;">
                <tr style="border-bottom:1px solid #f1f5f9;">
                    <td style="padding:10px 0; color:#64748b; width:45%;"><strong>🦠 الحالة الأكثر ترجيحاً (Top-1 Condition)</strong></td>
                    <td style="padding:10px 0; font-weight:bold; color:#0f172a; font-size:1.15rem;">
                        {result['top1_disease']}
                    </td>
                </tr>
                <tr style="border-bottom:1px solid #f1f5f9;">
                    <td style="padding:10px 0; color:#64748b;"><strong>🎯 مستوى الثقة الإحصائية (Confidence Level)</strong></td>
                    <td style="padding:10px 0;">
                        <span class="{conf_badge}">{conf} Confidence</span>
                    </td>
                </tr>
                <tr style="border-bottom:1px solid #f1f5f9;">
                    <td style="padding:10px 0; color:#64748b;"><strong>🏥 التخصص الطبي الموصى به (Specialty)</strong></td>
                    <td style="padding:10px 0; font-weight:bold; color:#0284c7;">
                        {result['specialty_display']}
                    </td>
                </tr>
                <tr>
                    <td style="padding:10px 0; color:#64748b;"><strong>🚦 درجة الإلحاح السريري (Clinical Urgency)</strong></td>
                    <td style="padding:10px 0;">
                        <span class="{urg_badge}">{urg_icon} {urg}</span>
                    </td>
                </tr>
            </table>
        </div>
        """, unsafe_allow_html=True)

        if result.get("emergency_instructions"):
            st.error(result["emergency_instructions"])

        # Top 3 Differential Candidates Table
        st.markdown("#### 🔬 الفرضيات التشخيصية الثلاث الأولى (Top 3 Candidates):")
        top3 = result.get("top3_diseases", [])
        c_cols = st.columns(len(top3))
        for idx, cand in enumerate(top3):
            with c_cols[idx]:
                st.markdown(f"""
                <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:12px; text-align:center;">
                    <div style="font-size:0.85rem; color:#64748b;">المرتبة #{idx+1}</div>
                    <div style="font-weight:bold; color:#1e293b; margin:4px 0;">{cand['disease']}</div>
                    <div style="font-size:0.85rem; color:#0284c7;">{cand['specialty']}</div>
                </div>
                """, unsafe_allow_html=True)

        # Description and 4 Precautions Expander
        with st.expander("📖 تفاصيل الحالة والنصائح الوقائية المعتمدة (Description & Precautions)", expanded=True):
            st.markdown(f"**نبذة عن الحالة:**\n{result.get('description', '')}")
            st.markdown("**إرشادات وقائية هامة (4 Precautions):**")
            for p in result.get("precautions", []):
                st.markdown(f"- 🔹 {p}")

        # Recommended Doctors in Tanta
        st.markdown("### 👨‍⚕️ الأطباء والمستشفيات المرشحة في طنطا / Recommended in Tanta")
        st.caption("ملاحظة: المستشفيات والمراكز حقيقية بطنطا، والأسماء المدرجة كنماذج تجريبية لتوضيح عمل النظام.")
        docs = result.get("doctors", [])
        if docs:
            for doc in docs:
                stars       = "⭐" * int(round(doc["rating"]))
                badge = '<span class="badge-sample">⚠️ بيانات تجريبية / Sample Data</span>' if doc.get("is_sample") else '<span class="badge-verified">✓ Verified Facility / جهة طبية موثقة</span>'
                maps_url = doc.get("google_maps_url") or f"https://www.google.com/maps/search/?api=1&query={doc.get('name', '')}+{doc.get('address', 'طنطا')}"
                st.markdown(f"""
                <div class="doctor-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <div>
                            <strong style="font-size:1.1rem; color:#0f172a;">{doc['name']}</strong>
                            &nbsp; {badge}
                        </div>
                        <span style="color:#d97706; font-weight:bold;">{stars} ({doc['rating']})</span>
                    </div>
                    <div style="color:#0284c7; font-weight:600; margin-top:2px;">{doc['specialty']}</div>
                    <div style="color:#475569; margin-top:4px;">🏥 {doc['hospital_or_clinic']} — 📍 {doc['address']}</div>
                    <div style="color:#334155; margin-top:4px;">📞 هاتف: <strong>{doc['phone']}</strong></div>
                    <a href="{maps_url}" target="_blank" class="maps-link-tag">🗺️ اتجاهات خرائط جوجل / Google Maps Directions ↗</a>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("لا توجد بيانات مسجلة حالياً لهذا التخصص في قاعدة بيانات طنطا.")

        # Bottom Disclaimer
        st.markdown(f"""
        <div class="bottom-disclaimer">
            {result['disclaimer']}
        </div>
        """, unsafe_allow_html=True)

elif should_run and not current_text:
    st.warning("⚠️ يُرجى كتابة الأعراض أولاً للبدء بالتحليل / Please enter your symptoms first.")

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("🎓 مشروع تخرج: Medical Guide (Tanta, Egypt) | تم التطوير باستخدام Python, scikit-learn & Streamlit")
