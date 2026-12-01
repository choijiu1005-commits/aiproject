
import streamlit as st
import streamlit.components.v1 as components
from google import genai
import html
import json

# ==========================================
# 1. 페이지 설정
# ==========================================
st.set_page_config(
    page_title="오늘의 배움 기록",
    page_icon="🌼",
    layout="wide"
)

# ==========================================
# 2. 디자인 CSS
# ==========================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Noto Sans KR', sans-serif;
}

.stApp {
    background-color: #FFF9EB;
}

.main .block-container {
    max-width: 1000px;
    padding-top: 2rem;
    padding-bottom: 4rem;
}

.hero {
    background: linear-gradient(135deg, #F8E5A6, #F4D77F);
    padding: 38px 25px;
    border-radius: 24px;
    text-align: center;
    margin-bottom: 25px;
    box-shadow: 0 5px 15px rgba(180, 145, 60, 0.08);
}

.hero h1 {
    color: #604B25;
    font-size: 32px;
    font-weight: 800;
    margin-bottom: 10px;
}

.hero p {
    color: #78633E;
    font-size: 15px;
    margin-bottom: 0;
}

.section-title {
    color: #70562B;
    font-size: 21px;
    font-weight: 800;
    margin-top: 25px;
    margin-bottom: 12px;
}

.info-box {
    background: #FFF1C9;
    border: 1px solid #F1DFAE;
    border-radius: 15px;
    padding: 16px;
    color: #745B30;
    margin-bottom: 15px;
}

.word-count {
    background: #FFF0C2;
    color: #78591F;
    border-radius: 12px;
    padding: 12px;
    text-align: center;
    font-weight: 700;
    margin: 10px 0 18px 0;
}

.result-box {
    background: #FFFEF9;
    border: 2px solid #EAD69F;
    border-radius: 18px;
    padding: 22px;
}

div.stButton > button {
    background-color: #EBCB70;
    color: #604B25;
    border: none;
    border-radius: 12px;
    font-weight: 700;
    min-height: 45px;
    transition: 0.2s;
}

div.stButton > button:hover {
    background-color: #DDB650;
    color: #FFFFFF;
}

div[data-testid="stExpander"] {
    background-color: #FFFEF8;
    border: 1px solid #EBDDBB;
    border-radius: 15px;
}

.stTextInput input, .stTextArea textarea {
    background-color: #FFFEF9;
    border-radius: 10px;
}

label, p {
    color: #685536;
}

hr {
    border-color: #EADDBF;
}

.footer {
    text-align: center;
    color: #A28B5D;
    font-size: 12px;
    margin-top: 45px;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. 40개 단어 및 뜻
# ==========================================
word_categories = {
    "1. 감정 및 느낌 표현": {
        "감동적인": "마음이 크게 움직여 깊이 느낌",
        "뜻깊은": "의미나 가치가 깊고 큼",
        "벅차오르는": "감정이 가득 차오르는 느낌",
        "설레는": "마음이 들떠서 두근거림",
        "뿌듯한": "벅찬 느낌으로 마음이 가득 찬 듯함",
        "아쉬운": "미련이 남아 서운하거나 안타까움",
        "경이로운": "놀랍고 신기할 정도로 대단함",
        "뭉클한": "어떤 감정이 갑자기 북받쳐 오르는 느낌",
        "신선한": "새롭고 생기가 있음",
        "숙연한": "엄숙하고 고요함"
    },

    "2. 배움과 깨달음": {
        "성찰": "자기의 마음을 반성하고 살핌",
        "통찰": "예리한 관찰력으로 사물을 꿰뚫어 봄",
        "깨달음": "생각하고 궁리하다가 어떤 이치를 알게 됨",
        "터득하다": "깊이 생각하여 이치를 깨달아 알아내다",
        "자각": "스스로 깨달아 앎",
        "시야": "사물을 보거나 생각하는 범위",
        "관점": "사물이나 현상을 관찰하는 태도나 방향",
        "가치관": "세계에 대한 평가의 근본적인 태도",
        "재발견": "이미 알려진 사물의 가치를 다시 찾아냄",
        "전환점": "상태나 방향이 바뀌는 계기"
    },

    "3. 태도 및 과정": {
        "열정": "어떤 일에 열중하는 마음",
        "헌신": "몸과 마음을 바쳐 있는 힘을 다함",
        "협력": "힘을 합하여 서로 도움",
        "소통": "뜻이 서로 통하여 오해가 없음",
        "인내": "어려움을 참고 견딤",
        "도전": "어려운 일에 맞서 나아감",
        "몰입": "깊이 파고들거나 빠짐",
        "책임감": "맡은 임무나 의무를 중히 여기는 마음",
        "배려": "도와주거나 보살펴 주려고 마음을 씀",
        "성실함": "정성스럽고 참됨"
    },

    "4. 변화와 다짐": {
        "성장": "사람이나 사물의 규모가 점점 커짐",
        "도약": "더 높은 단계로 발전함",
        "밑거름": "어떤 일이 이루어지는 데 바탕이 되는 것",
        "원동력": "어떤 일을 추진하는 데 근원이 되는 힘",
        "이정표": "나아가는 방향이나 목표를 비유적으로 이르는 말",
        "발자취": "지나온 과정이나 업적",
        "지향하다": "어떤 목표를 향하여 나아가다",
        "함양하다": "능력이나 품성을 길러 내다",
        "실천하다": "생각한 바를 실제로 행하다",
        "나아가다": "앞으로 향하여 가다"
    }
}

# ==========================================
# 4. 세션 상태 초기화
# ==========================================
if "result" not in st.session_state:
    st.session_state.result = ""

if "education_name" not in st.session_state:
    st.session_state.education_name = ""

# ==========================================
# 5. Gemini API 함수
# ==========================================
def generate_review(education, selected_words, simple_review):

    api_key = st.secrets.get("gamini_api")

    if not api_key:
        raise ValueError(
            "Streamlit Secrets에서 gamini_api 키를 찾을 수 없습니다."
        )

    client = genai.Client(api_key=api_key)

    prompt = f"""
너는 대한민국 고등학교 1학년 학생의 교육 소감문 작성을 도와주는 도우미야.

다음 정보를 바탕으로 교육 소감문을 작성해 줘.

[교육명]
{education}

[선택한 단어]
{", ".join(selected_words)}

[학생이 직접 입력한 간단한 소감]
{simple_review if simple_review.strip() else "별도의 소감 입력 없음"}

[작성 조건]

1. 약 300~400자 분량으로 작성해 줘.
2. 제목 없이 소감문 본문만 작성해 줘.
3. 고등학생이 직접 작성한 것처럼 자연스럽고 편안한 문체를 사용해 줘.
4. 지나치게 어려운 표현이나 과장된 표현은 사용하지 마.
5. 선택한 단어 중 교육 내용과 문맥에 어울리는 단어를 최대한 활용해 줘.
6. 모든 단어를 억지로 넣을 필요는 없어.
7. 교육명과 학생이 입력한 간단한 소감을 중심으로 구체적으로 작성해 줘.
8. 교육을 통해 무엇을 배우고 느꼈는지, 앞으로 어떤 태도를 가지게 되었는지 자연스럽게 연결해 줘.
9. 학생이 알려주지 않은 구체적인 활동이나 경험을 실제로 있었던 일처럼 지어내지 마.
10. 불필요한 인사말이나 작성 과정에 대한 설명은 넣지 마.

소감문 본문만 출력해 줘.
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    if not response.text:
        raise ValueError("AI가 소감문을 생성하지 못했습니다.")

    return response.text.strip()


# ==========================================
# 6. 상단 메인 화면
# ==========================================
st.markdown("""
<div class="hero">
    <h1>오늘의 배움 기록</h1>
    <p>작은 배움도 소중한 기록이 됩니다.</p>
    <p>나의 생각과 느낌을 담아 나만의 소감문을 만들어 보세요.</p>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 7. 교육명 입력
# ==========================================
st.markdown(
    '<div class="section-title">01. 어떤 교육을 들었나요?</div>',
    unsafe_allow_html=True
)

education = st.text_input(
    "교육명",
    placeholder="예: 학교폭력 예방교육, 생명존중교육, 진로교육 등",
    key="education_input"
)

# ==========================================
# 8. 단어 선택
# ==========================================
st.markdown(
    '<div class="section-title">02. 소감문에 들어갈 단어 선택</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="info-box">
    아래 4개 분야에서 소감문에 사용하고 싶은 단어를 선택해 주세요.<br>
    각 단어에 마우스를 올리거나 아래 설명을 확인하면 뜻을 알 수 있어요.
</div>
""", unsafe_allow_html=True)

# 단어 상태 초기화
for category, words in word_categories.items():
    for word in words:
        key = f"word_{word}"
        if key not in st.session_state:
            st.session_state[key] = False

# 선택 개수 계산
def get_selected_words():
    selected = []
    for category, words in word_categories.items():
        for word in words:
            if st.session_state.get(f"word_{word}", False):
                selected.append(word)
    return selected

selected_words = get_selected_words()

# 선택 개수 표시
count_placeholder = st.empty()

def show_count():
    count = len(get_selected_words())
    count_placeholder.markdown(
        f'<div class="word-count">현재 선택한 단어: {count}개 / 최소 5개 ~ 최대 40개</div>',
        unsafe_allow_html=True
    )

show_count()

# 4개 분야별 단어 출력
for category, words in word_categories.items():

    with st.expander(category, expanded=True):

        word_list = list(words.items())

        col1, col2 = st.columns(2)

        for i, (word, meaning) in enumerate(word_list):

            target_col = col1 if i % 2 == 0 else col2

            with target_col:

                current_count = len(get_selected_words())

                checked = st.session_state.get(
                    f"word_{word}", False
                )

                st.checkbox(
                    word,
                    key=f"word_{word}",
                    disabled=(current_count >= 40 and not checked),
                    help=meaning
                )

                st.caption(meaning)

# 선택 개수 다시 계산
selected_words = get_selected_words()
show_count()

# ==========================================
# 9. 간단한 소감 입력
# ==========================================
st.markdown(
    '<div class="section-title">03. 나의 간단한 소감</div>',
    unsafe_allow_html=True
)

st.caption("선택사항입니다. 입력하지 않아도 소감문을 만들 수 있어요.")

simple_review = st.text_area(
    "교육을 듣고 느낀 점",
    placeholder="예: 평소에는 깊게 생각하지 않았던 주제였지만 이번 교육을 통해 새로운 사실을 알게 되었다...",
    height=120
)

# ==========================================
# 10. 소감문 생성
# ==========================================
st.markdown("---")

if st.button("소감문 만들기", use_container_width=True):

    selected_words = get_selected_words()

    if not education.strip():
        st.warning("교육명을 먼저 입력해 주세요.")

    elif len(selected_words) < 5:
        st.warning("소감문에 사용할 단어를 최소 5개 선택해 주세요.")

    elif len(selected_words) > 40:
        st.warning("단어는 최대 40개까지 선택할 수 있습니다.")

    else:
        with st.spinner("나만의 소감문을 작성하고 있어요..."):

            try:
                result = generate_review(
                    education,
                    selected_words,
                    simple_review
                )

                st.session_state.result = result
                st.session_state.education_name = education

            except Exception as e:
                st.error(f"소감문 생성 중 오류가 발생했습니다: {e}")

# ==========================================
# 11. 결과 화면
# ==========================================
if st.session_state.result:

    st.markdown("---")

    st.markdown(
        '<div class="section-title">나의 소감문</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="result-box">',
        unsafe_allow_html=True
    )

    st.markdown(
        st.session_state.result
    )

    st.markdown(
        '</div>',
        unsafe_allow_html=True
    )

    st.write("")

    # 복사하기 버튼
    safe_text = json.dumps(st.session_state.result, ensure_ascii=False)
    
    components.html(
        f"""
        <div style="font-family: sans-serif;">
            <button id="copyBtn" style="
                width:100%;
                padding:13px;
                background:#EBCB70;
                color:#604B25;
                border:none;
                border-radius:10px;
                font-weight:bold;
                font-size:15px;
                cursor:pointer;
            ">소감문 복사하기</button>
            <p id="copyMessage" style="
                text-align:center;
                color:#80652F;
                font-size:12px;
            "></p>
        </div>

        <script>
        const reviewText = {safe_text};
        const button = document.getElementById("copyBtn");
        const message = document.getElementById("copyMessage");

        button.addEventListener("click", async () => {{
            try {{
                await navigator.clipboard.writeText(reviewText);
                message.innerText = "소감문이 복사되었습니다!";
            }} catch (error) {{
                message.innerText = "복사가 지원되지 않는 환경입니다. 아래 텍스트를 직접 복사해 주세요.";
            }}
        }});
        </script>
        """,
        height=65
    )

    # 복사 실패 시 사용할 수 있는 대체 텍스트
    with st.expander("소감문 직접 복사하기"):
        st.code(st.session_state.result, language=None)

    st.write("")

    if st.button("다시 생성하기", use_container_width=True):
        st.session_state.result = ""
        st.rerun()

# ==========================================
# 12. 하단 안내
# ==========================================
st.markdown("""
<div class="footer">
    TODAY'S LEARNING RECORD<br>
    나의 배움과 성장을 기록하는 공간
</div>
""", unsafe_allow_html=True)

