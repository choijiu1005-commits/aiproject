
import streamlit as st
import requests
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="구름 가득 날씨",
    page_icon="☁️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")
API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)

# Streamlit Cloud Secrets에서 API KEY 가져오기
try:
    API_KEY = unquote(str(st.secrets["kma_api"]).strip())
except Exception:
    st.error("API KEY를 찾을 수 없습니다. Streamlit Secrets 설정을 확인해주세요.")
    st.stop()


# ==========================================
# 2. 전국 주요 도시 좌표
# ==========================================

CITIES = {
    "서울": (60, 127),
    "부산": (98, 76),
    "대구": (89, 90),
    "인천": (55, 124),
    "광주": (58, 74),
    "대전": (67, 100),
    "울산": (102, 84),
    "세종": (66, 103),
    "수원": (60, 121),
    "춘천": (73, 134),
    "강릉": (92, 131),
    "청주": (69, 106),
    "전주": (63, 89),
    "목포": (50, 67),
    "포항": (102, 94),
    "창원": (90, 77),
    "제주": (52, 38)
}


# ==========================================
# 3. 구름 배경 디자인
# ==========================================

st.markdown("""
<style>

.stApp {
    background: linear-gradient(
        180deg,
        #83d5ff 0%,
        #b5e8ff 45%,
        #e3f6ff 100%
    );
}

.main .block-container {
    position: relative;
    z-index: 1;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.cloud {
    position: fixed;
    width: 130px;
    height: 45px;
    background: rgba(255,255,255,0.65);
    border-radius: 50px;
    filter: blur(1px);
    z-index: 0;
    pointer-events: none;
    animation: cloudMove linear infinite;
}

.cloud:before,
.cloud:after {
    content: "";
    position: absolute;
    background: rgba(255,255,255,0.75);
    border-radius: 50%;
}

.cloud:before {
    width: 65px;
    height: 65px;
    top: -30px;
    left: 20px;
}

.cloud:after {
    width: 80px;
    height: 80px;
    top: -40px;
    right: 15px;
}

@keyframes cloudMove {
    from {
        transform: translateX(-250px);
    }
    to {
        transform: translateX(110vw);
    }
}

.cloud1 {
    top: 10%;
    animation-duration: 35s;
}

.cloud2 {
    top: 25%;
    animation-duration: 48s;
    animation-delay: -15s;
}

.cloud3 {
    top: 45%;
    animation-duration: 40s;
    animation-delay: -20s;
}

.cloud4 {
    top: 65%;
    animation-duration: 55s;
    animation-delay: -30s;
}

.cloud5 {
    top: 80%;
    animation-duration: 42s;
    animation-delay: -10s;
}

.cloud6 {
    top: 35%;
    animation-duration: 60s;
    animation-delay: -40s;
}

.cloud7 {
    top: 90%;
    animation-duration: 50s;
    animation-delay: -25s;
}

.title {
    text-align: center;
    color: #155b87;
    font-size: 42px;
    font-weight: 900;
    margin-bottom: 5px;
}

.subtitle {
    text-align: center;
    color: #397da5;
    font-size: 17px;
    margin-bottom: 25px;
}

.current-card {
    background: rgba(255,255,255,0.75);
    border-radius: 30px;
    padding: 35px 20px;
    text-align: center;
    box-shadow: 0 8px 25px rgba(44,130,180,0.12);
    margin-bottom: 25px;
}

.current-temp {
    font-size: 85px;
    font-weight: 900;
    color: #176a9e;
}

.current-weather {
    font-size: 25px;
    color: #397da5;
    font-weight: bold;
}

.current-location {
    font-size: 20px;
    color: #397da5;
}

.temp-range {
    font-size: 18px;
    color: #397da5;
    margin-top: 12px;
}

.section-title {
    color: #155b87;
    font-size: 26px;
    font-weight: 900;
    margin-top: 25px;
    margin-bottom: 15px;
}

.day-title {
    background: rgba(255,255,255,0.65);
    color: #155b87;
    padding: 13px;
    border-radius: 15px;
    font-size: 20px;
    font-weight: bold;
    margin-top: 18px;
    margin-bottom: 10px;
}

.forecast-card {
    background: rgba(255,255,255,0.85);
    border-radius: 22px;
    padding: 20px 10px;
    text-align: center;
    box-shadow: 0 5px 15px rgba(44,130,180,0.10);
    min-height: 175px;
}

.forecast-time {
    font-size: 18px;
    color: #397da5;
    font-weight: bold;
}

.forecast-weather {
    font-size: 21px;
    color: #155b87;
    font-weight: bold;
    margin: 13px 0;
}

.forecast-temp {
    font-size: 28px;
    color: #176a9e;
    font-weight: 900;
}

.forecast-pop {
    font-size: 15px;
    color: #5995b8;
    margin-top: 10px;
}

.footer {
    text-align: center;
    color: #397da5;
    margin-top: 35px;
    font-size: 13px;
}

div[data-testid="stSelectbox"] label {
    color: #155b87;
    font-weight: bold;
}

</style>

<div class="cloud cloud1"></div>
<div class="cloud cloud2"></div>
<div class="cloud cloud3"></div>
<div class="cloud cloud4"></div>
<div class="cloud cloud5"></div>
<div class="cloud cloud6"></div>
<div class="cloud cloud7"></div>

""", unsafe_allow_html=True)


# ==========================================
# 4. API 요청 함수
# ==========================================

@st.cache_data(ttl=300, show_spinner=False)
def call_api(endpoint, params):

    url = f"{API_URL}/{endpoint}"

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    try:
        data = response.json()
    except ValueError:
        raise Exception(
            "API 응답을 JSON으로 읽을 수 없습니다. "
            "인증키와 API 응답 형식을 확인해주세요."
        )

    header = data.get("response", {}).get("header", {})

    result_code = header.get("resultCode")

    if result_code not in ("00", "0", None):
        raise Exception(
            f"기상청 API 오류: {result_code} "
            f"{header.get('resultMsg', '')}"
        )

    body = data.get("response", {}).get("body", {})
    items = body.get("items", {}).get("item", [])

    if isinstance(items, dict):
        items = [items]

    return items


# ==========================================
# 5. 가장 최근 단기예보 발표시간 찾기
# ==========================================

def get_forecast_base(now):

    available_time = now - timedelta(minutes=10)

    base_hours = [23, 20, 17, 14, 11, 8, 5, 2]

    candidates = []

    for day_offset in range(3):

        date = (available_time - timedelta(days=day_offset)).date()

        for hour in base_hours:

            base_dt = datetime(
                date.year,
                date.month,
                date.day,
                hour,
                0,
                tzinfo=KST
            )

            if base_dt <= available_time:
                candidates.append(base_dt)

    candidates.sort(reverse=True)

    if not candidates:
        raise Exception("예보 발표시간을 찾지 못했습니다.")

    return candidates


# ==========================================
# 6. 단기예보 가져오기
# ==========================================

def get_forecast(nx, ny, now):

    candidates = get_forecast_base(now)

    last_error = None

    for base in candidates:

        params = {
            "serviceKey": API_KEY,
            "pageNo": 1,
            "numOfRows": 2000,
            "dataType": "JSON",
            "base_date": base.strftime("%Y%m%d"),
            "base_time": base.strftime("%H%M"),
            "nx": nx,
            "ny": ny
        }

        try:

            items = call_api(
                "getVilageFcst",
                params
            )

            if items:
                return items

        except Exception as e:
            last_error = e

    raise Exception(
        f"단기예보를 가져오지 못했습니다: {last_error}"
    )


# ==========================================
# 7. 현재 실황 가져오기
# ==========================================

def get_current_observation(nx, ny, now):

    available_time = now - timedelta(minutes=10)

    last_error = None

    for i in range(25):

        base = available_time - timedelta(hours=i)

        params = {
            "serviceKey": API_KEY,
            "pageNo": 1,
            "numOfRows": 100,
            "dataType": "JSON",
            "base_date": base.strftime("%Y%m%d"),
            "base_time": base.strftime("%H00"),
            "nx": nx,
            "ny": ny
        }

        try:

            items = call_api(
                "getUltraSrtNcst",
                params
            )

            if items:
                return {
                    item["category"]: item["obsrValue"]
                    for item in items
                }

        except Exception as e:
            last_error = e

    raise Exception(
        f"현재 실황을 가져오지 못했습니다: {last_error}"
    )


# ==========================================
# 8. 원하는 시간의 예보값 찾기
# ==========================================

def get_nearest_value(items, date, target_time, category):

    matched = []

    for item in items:

        if item.get("fcstDate") != date:
            continue

        if item.get("category") != category:
            continue

        try:

            forecast_dt = datetime.strptime(
                item["fcstDate"] + item["fcstTime"],
                "%Y%m%d%H%M"
            )

            target_dt = datetime.strptime(
                date + target_time,
                "%Y%m%d%H%M"
            )

            difference = abs(
                (forecast_dt - target_dt).total_seconds()
            )

            matched.append(
                (difference, item["fcstValue"])
            )

        except (ValueError, KeyError):
            continue

    if not matched:
        return None

    matched.sort(key=lambda x: x[0])

    return matched[0][1]


# ==========================================
# 9. 날씨 상태 변환
# ==========================================

def weather_text(sky, pty):

    if pty is not None:

        pty = str(pty)

        weather = {
            "1": "비",
            "2": "비와 눈",
            "3": "눈",
            "4": "소나기",
            "5": "빗방울",
            "6": "빗방울과 눈",
            "7": "눈날림"
        }

        if pty in weather:
            return weather[pty]

    if sky is not None:

        sky = str(sky)

        sky_weather = {
            "1": "맑음",
            "3": "구름 많음",
            "4": "흐림"
        }

        return sky_weather.get(sky, "정보 확인 중")

    return "정보 확인 중"


# ==========================================
# 10. 오늘의 최고·최저 기온
# ==========================================

def get_today_range(items, today):

    maximum = get_nearest_value(
        items, today, "1200", "TMX"
    )

    minimum = get_nearest_value(
        items, today, "0600", "TMN"
    )

    if maximum is None:

        values = [
            float(item["fcstValue"])
            for item in items
            if item.get("fcstDate") == today
            and item.get("category") == "TMP"
        ]

        maximum = max(values) if values else None

    if minimum is None:

        values = [
            float(item["fcstValue"])
            for item in items
            if item.get("fcstDate") == today
            and item.get("category") == "TMP"
        ]

        minimum = min(values) if values else None

    return maximum, minimum


# ==========================================
# 11. 화면 제목
# ==========================================

st.markdown(
    '<div class="title">구름 가득 날씨</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">오늘의 날씨와 앞으로 3일간의 예보</div>',
    unsafe_allow_html=True
)


# ==========================================
# 12. 지역 선택
# ==========================================

col1, col2, col3 = st.columns([1, 2, 1])

with col2:

    city = st.selectbox(
        "지역을 선택해주세요.",
        list(CITIES.keys())
    )

    if st.button(
        "날씨 새로고침",
        use_container_width=True
    ):
        st.cache_data.clear()
        st.rerun()


# ==========================================
# 13. 날씨 데이터 가져오기
# ==========================================

nx, ny = CITIES[city]

now = datetime.now(KST)

today = now.strftime("%Y%m%d")

try:

    with st.spinner("구름을 모으는 중... 날씨 정보를 가져오고 있어요."):

        forecast_items = get_forecast(
            nx, ny, now
        )

        try:
            observation = get_current_observation(
                nx, ny, now
            )
        except Exception:
            observation = {}

    # 현재 기온
    current_temp = observation.get("T1H")

    if current_temp is None:

        current_temp = get_nearest_value(
            forecast_items,
            today,
            now.strftime("%H00"),
            "TMP"
        )

    # 현재 날씨 상태
    current_sky = get_nearest_value(
        forecast_items,
        today,
        now.strftime("%H00"),
        "SKY"
    )

    current_pty = observation.get("PTY")

    if current_pty is None:
        current_pty = get_nearest_value(
            forecast_items,
            today,
            now.strftime("%H00"),
            "PTY"
        )

    current_weather = weather_text(
        current_sky,
        current_pty
    )

    # 최고 / 최저 기온
    maximum, minimum = get_today_range(
        forecast_items,
        today
    )

    # ======================================
    # 14. 현재 날씨 화면
    # ======================================

    temp_display = (
        f"{float(current_temp):.1f}°"
        if current_temp is not None
        else "--°"
    )

    max_display = (
        f"{float(maximum):.1f}°"
        if maximum is not None
        else "--°"
    )

    min_display = (
        f"{float(minimum):.1f}°"
        if minimum is not None
        else "--°"
    )

    st.markdown(f"""
    <div class="current-card">

        <div class="current-location">
            {city} · 오늘의 날씨
        </div>

        <div class="current-temp">
            {temp_display}
        </div>

        <div class="current-weather">
            {current_weather}
        </div>

        <div class="temp-range">
            최고 {max_display}
            &nbsp;&nbsp;|&nbsp;&nbsp;
            최저 {min_display}
        </div>

    </div>
    """, unsafe_allow_html=True)


    # ======================================
    # 15. 3일간 날씨 예보
    # ======================================

    st.markdown(
        '<div class="section-title">앞으로 3일간의 날씨</div>',
        unsafe_allow_html=True
    )

    periods = [
        ("아침", "0600"),
        ("정오", "1200"),
        ("저녁", "1800")
    ]

    weekday_names = [
        "월요일", "화요일", "수요일",
        "목요일", "금요일", "토요일", "일요일"
    ]

    for day_offset in range(3):

        forecast_date = now.date() + timedelta(
            days=day_offset
        )

        date_string = forecast_date.strftime(
            "%Y%m%d"
        )

        weekday = weekday_names[
            forecast_date.weekday()
        ]

        if day_offset == 0:
            day_name = "오늘"
        elif day_offset == 1:
            day_name = "내일"
        else:
            day_name = "모레"

        date_display = forecast_date.strftime(
            "%m월 %d일"
        )

        st.markdown(
            f"""
            <div class="day-title">
                {day_name} · {date_display} · {weekday}
            </div>
            """,
            unsafe_allow_html=True
        )

        columns = st.columns(3)

        for col, (period_name, target_time) in zip(
            columns, periods
        ):

            temperature = get_nearest_value(
                forecast_items,
                date_string,
                target_time,
                "TMP"
            )

            sky = get_nearest_value(
                forecast_items,
                date_string,
                target_time,
                "SKY"
            )

            pty = get_nearest_value(
                forecast_items,
                date_string,
                target_time,
                "PTY"
            )

            pop = get_nearest_value(
                forecast_items,
                date_string,
                target_time,
                "POP"
            )

            condition = weather_text(sky, pty)

            temp_text = (
                f"{float(temperature):.1f}°"
                if temperature is not None
                else "--°"
            )

            pop_text = (
                f"강수확률 {pop}%"
                if pop is not None
                else "강수확률 정보 없음"
            )

            with col:

                st.markdown(f"""
                <div class="forecast-card">

                    <div class="forecast-time">
                        {period_name}
                    </div>

                    <div class="forecast-weather">
                        {condition}
                    </div>

                    <div class="forecast-temp">
                        {temp_text}
                    </div>

                    <div class="forecast-pop">
                        {pop_text}
                    </div>

                </div>
                """, unsafe_allow_html=True)


    # ======================================
    # 16. 출처 표시
    # ======================================

    st.markdown("""
    <div class="footer">
        기상청 단기예보 조회서비스 API 활용<br>
        날씨 정보는 기상청 발표 자료를 기준으로 합니다.
    </div>
    """, unsafe_allow_html=True)


except Exception as e:

    st.error("날씨 정보를 불러오지 못했습니다.")

    st.warning(
        "잠시 후 다시 시도하거나 API 인증키와 "
        "기상청 API 사용 신청 상태를 확인해주세요."
    )

    st.caption(f"오류 내용: {e}")

