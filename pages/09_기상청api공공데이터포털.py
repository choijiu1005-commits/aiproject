
import streamlit as st
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# -----------------------------
# 페이지 설정
# -----------------------------
st.set_page_config(
    page_title="오늘의 날씨",
    page_icon="☁️",
    layout="wide"
)

# -----------------------------
# 디자인
# -----------------------------
st.title("☁️ 오늘의 날씨")
st.subheader("하늘의 변화를 한눈에 확인해 보세요.")

st.markdown(
    """
    <style>
    .stApp {
        background-color: #eaf6ff;
    }
    [data-testid="stMetric"] {
        background-color: white;
        padding: 18px;
        border-radius: 15px;
        border: 1px solid #d4eaff;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# -----------------------------
# 기상청 API 설정
# -----------------------------
API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)

try:
    API_KEY = unquote(str(st.secrets["kma_api"]).strip())
except Exception:
    st.error(
        "API 키를 찾을 수 없습니다. "
        "Streamlit Cloud의 Secrets 설정을 확인해 주세요."
    )
    st.stop()

# -----------------------------
# 전국 주요 도시 좌표
# -----------------------------
cities = {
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

# -----------------------------
# 한국 시간
# -----------------------------
now = datetime.now(ZoneInfo("Asia/Seoul"))

# -----------------------------
# API 기준 날짜와 시간 계산
# -----------------------------
def get_base_time(current_time):
    issue_times = [
        "0200", "0500", "0800", "1100",
        "1400", "1700", "2000", "2300"
    ]

    available_time = current_time - timedelta(minutes=10)

    for issue in reversed(issue_times):
        issue_datetime = available_time.replace(
            hour=int(issue[:2]),
            minute=0,
            second=0,
            microsecond=0
        )

        if issue_datetime <= available_time:
            return (
                issue_datetime.strftime("%Y%m%d"),
                issue
            )

    previous_day = current_time - timedelta(days=1)
    return previous_day.strftime("%Y%m%d"), "2300"


# -----------------------------
# API 요청 함수
# -----------------------------
def call_api(endpoint, params):
    params["serviceKey"] = API_KEY
    params["dataType"] = "JSON"

    url = f"{API_URL}/{endpoint}"

    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    header = data.get("response", {}).get("header", {})
    result_code = header.get("resultCode")

    if result_code not in ("00", "0", None):
        message = header.get("resultMsg", "알 수 없는 오류")
        raise Exception(f"기상청 API 오류: {message}")

    body = data.get("response", {}).get("body", {})
    items = body.get("items", {}).get("item", [])

    if isinstance(items, dict):
        items = [items]

    return items


# -----------------------------
# 단기예보 가져오기
# -----------------------------
@st.cache_data(ttl=600)
def get_forecast(nx, ny, base_date, base_time):
    params = {
        "numOfRows": 2000,
        "pageNo": 1,
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny
    }

    return call_api("getVilageFcst", params)


# -----------------------------
# 특정 시간에 가까운 예보 찾기
# -----------------------------
def find_nearest(items, target_date, target_time, category):
    candidates = []

    target_datetime = datetime.strptime(
        target_date + target_time,
        "%Y%m%d%H%M"
    )

    for item in items:
        if item.get("fcstDate") != target_date:
            continue

        if item.get("category") != category:
            continue

        forecast_datetime = datetime.strptime(
            item["fcstDate"] + item["fcstTime"],
            "%Y%m%d%H%M"
        )

        difference = abs(
            (forecast_datetime - target_datetime).total_seconds()
        )

        candidates.append((difference, item["fcstValue"]))

    if not candidates:
        return None

    candidates.sort(key=lambda x: x[0])

    # 목표 시간에서 3시간 이상 차이가 나면 사용하지 않음
    if candidates[0][0] > 3 * 60 * 60:
        return None

    return candidates[0][1]


# -----------------------------
# 날씨 상태 변환
# -----------------------------
def get_weather(sky, pty):
    if pty is not None:
        pty = str(pty)

        weather = {
            "1": ("비", "🌧️"),
            "2": ("비/눈", "🌨️"),
            "3": ("눈", "❄️"),
            "4": ("소나기", "🌦️"),
            "5": ("빗방울", "🌦️"),
            "6": ("빗방울/눈날림", "🌨️"),
            "7": ("눈날림", "❄️")
        }

        if pty in weather:
            return weather[pty]

    if sky is None:
        return ("정보 없음", "☁️")

    sky = str(sky)

    if sky == "1":
        return ("맑음", "☀️")
    elif sky == "3":
        return ("구름 많음", "⛅")
    elif sky == "4":
        return ("흐림", "☁️")

    return ("정보 없음", "☁️")


# -----------------------------
# 기온 최고/최저 구하기
# -----------------------------
def get_temperature_range(items, target_date):
    max_temp = []
    min_temp = []

    for item in items:
        if item.get("fcstDate") != target_date:
            continue

        category = item.get("category")
        value = item.get("fcstValue")

        if category == "TMX":
            try:
                max_temp.append(float(value))
            except (TypeError, ValueError):
                pass

        elif category == "TMN":
            try:
                min_temp.append(float(value))
            except (TypeError, ValueError):
                pass

    if max_temp and min_temp:
        return max(max_temp), min(min_temp)

    # TMX, TMN이 없으면 TMP 자료로 계산
    temperatures = []

    for item in items:
        if (
            item.get("fcstDate") == target_date
            and item.get("category") == "TMP"
        ):
            try:
                temperatures.append(float(item["fcstValue"]))
            except (TypeError, ValueError):
                pass

    if temperatures:
        return max(temperatures), min(temperatures)

    return None, None


# -----------------------------
# 지역 선택
# -----------------------------
st.markdown("---")

selected_city = st.selectbox(
    "지역을 선택해 주세요.",
    list(cities.keys())
)

nx, ny = cities[selected_city]

# -----------------------------
# 날씨 데이터 가져오기
# -----------------------------
try:
    base_date, base_time = get_base_time(now)

    with st.spinner("날씨 정보를 불러오는 중이에요..."):
        forecast_items = get_forecast(
            nx, ny, base_date, base_time
        )

    if not forecast_items:
        st.error("날씨 정보가 없습니다. 잠시 후 다시 시도해 주세요.")
        st.stop()

    # -----------------------------
    # 오늘 날씨
    # -----------------------------
    today = now.strftime("%Y%m%d")

    current_temp = find_nearest(
        forecast_items, today,
        now.strftime("%H") + "00", "TMP"
    )

    current_sky = find_nearest(
        forecast_items, today,
        now.strftime("%H") + "00", "SKY"
    )

    current_pty = find_nearest(
        forecast_items, today,
        now.strftime("%H") + "00", "PTY"
    )

    weather_name, weather_icon = get_weather(
        current_sky, current_pty
    )

    max_temp, min_temp = get_temperature_range(
        forecast_items, today
    )

    st.markdown(f"## {selected_city}의 오늘 날씨")

    st.caption(now.strftime("%Y년 %m월 %d일 %H시 기준"))

    st.markdown(f"# {weather_icon} {weather_name}")

    if current_temp is not None:
        st.metric(
            "현재 기온",
            f"{float(current_temp):.1f} °C"
        )
    else:
        st.info("현재 기온 정보를 확인할 수 없습니다.")

    col1, col2 = st.columns(2)

    with col1:
        if max_temp is not None:
            st.metric(
                "오늘 최고 기온",
                f"{max_temp:.1f} °C"
            )
        else:
            st.metric("오늘 최고 기온", "정보 없음")

    with col2:
        if min_temp is not None:
            st.metric(
                "오늘 최저 기온",
                f"{min_temp:.1f} °C"
            )
        else:
            st.metric("오늘 최저 기온", "정보 없음")

    # -----------------------------
    # 3일 예보
    # -----------------------------
    st.markdown("---")
    st.title("☁️ 앞으로 3일간 날씨")
    st.caption("아침 · 정오 · 저녁 시간대별 예보")

    time_slots = [
        ("아침", "0600"),
        ("정오", "1200"),
        ("저녁", "1800")
    ]

    for day_offset in range(3):
        forecast_date = now.date() + timedelta(days=day_offset)
        date_string = forecast_date.strftime("%Y%m%d")

        st.markdown("---")
        st.subheader(
            f"📅 {forecast_date.strftime('%m월 %d일')} "
            f"({['월','화','수','목','금','토','일'][forecast_date.weekday()]})"
        )

        columns = st.columns(3)

        for index, (slot_name, slot_time) in enumerate(time_slots):
            with columns[index]:
                st.container(border=True)

                st.markdown(f"### {slot_name}")

                temp = find_nearest(
                    forecast_items,
                    date_string,
                    slot_time,
                    "TMP"
                )

                sky = find_nearest(
                    forecast_items,
                    date_string,
                    slot_time,
                    "SKY"
                )

                pty = find_nearest(
                    forecast_items,
                    date_string,
                    slot_time,
                    "PTY"
                )

                pop = find_nearest(
                    forecast_items,
                    date_string,
                    slot_time,
                    "POP"
                )

                name, icon = get_weather(sky, pty)

                st.markdown(f"## {icon}")
                st.write(name)

                if temp is not None:
                    st.metric(
                        "기온",
                        f"{float(temp):.1f} °C"
                    )
                else:
                    st.write("기온 정보 없음")

                if pop is not None:
                    st.write(f"강수확률 {pop}%")
                else:
                    st.write("강수확률 정보 없음")

    st.markdown("---")
    st.caption("자료 제공: 기상청 단기예보 API")

except Exception as error:
    st.error("날씨 정보를 불러오지 못했습니다.")
    st.exception(error)
