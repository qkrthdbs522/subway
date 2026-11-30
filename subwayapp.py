import datetime
import os
import dotenv
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import streamlit as st

dotenv.load_dotenv()
인증키 = os.getenv("seoulkey")

plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

st.set_page_config(page_title="서울 지하철 승하차 분석", layout="wide")

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
        }
        .manual-box {
            line-height: 1.8;
        }
    </style>
    """,
    unsafe_allow_html=True
)

with st.sidebar:
    st.header("조회 조건 설정")
    selected_date = st.date_input(
        "사용일자를 선택하세요",
        value=datetime.date.today() - datetime.timedelta(days=4),
        max_value=datetime.date.today()
    )

st.markdown(
    "<h1 style='text-align: center; margin-bottom: 0.5rem;'>🚇 서울시 지하철 일별 승하차 인원 분석</h1>",
    unsafe_allow_html=True
)

with st.expander("📘 프로젝트 설명서 보기 (클릭해 보세요)"):
    st.markdown(
        """
        <div class='manual-box'>
            <strong>1. 데이터 조회:</strong> 서울 열린데이터광장 CardSubwayStatsNew API로 선택한 일자의 지하철 역·노선별 승하차 인원을 조회합니다.<br>
            <strong>2. 주요 분석:</strong> 수집 데이터 품질 확인, 총승객수 요약 통계, 상위 3개 역 순위 및 상위 10개 역(호선) 집계를 제공합니다.<br>
            <strong>3. 시각화 활용:</strong> 상위 10개 역(호선)의 총승객수를 막대그래프와 상세 데이터 표로 확인할 수 있습니다.
        </div>
        """,
        unsafe_allow_html=True
    )
    st.error("README.md 파일에서 더 자세한 설명을 볼 수 있습니다. (오른쪽 상단 깃허브 아이콘 클릭)")

if selected_date is None:
    st.markdown("---")
    st.info("사이드바에서 사용일자를 선택해 주세요.")
    st.stop()

st.divider()

use_ymd = selected_date.strftime("%Y%m%d")
url = f"http://openapi.seoul.go.kr:8088/{인증키}/json/CardSubwayStatsNew/1/1000/{use_ymd}"
response = requests.get(url)
data = response.json()

if "CardSubwayStatsNew" not in data or "row" not in data["CardSubwayStatsNew"] or len(data["CardSubwayStatsNew"]["row"]) == 0:
    st.warning("해당 사용일자의 데이터가 없습니다. 사이드바에서 다른 날짜를 선택해주세요.")
else:
    rows = data["CardSubwayStatsNew"]["row"]
    df = pd.DataFrame(rows)
    df["GTON_TNOPE"] = pd.to_numeric(df["GTON_TNOPE"], errors="coerce")
    df["GTOFF_TNOPE"] = pd.to_numeric(df["GTOFF_TNOPE"], errors="coerce")
    df["총승객수"] = df["GTON_TNOPE"] + df["GTOFF_TNOPE"]

    st.subheader(f"📊 {selected_date.strftime('%Y년 %m월 %d일')} 데이터 기본 정보")
    col1, col2, col3 = st.columns(3)
    col1.metric("총 수집된 역/노선 수", f"{len(df):,} 개")
    col2.metric("결측치", f"{df.isnull().sum().sum():,} 개")
    col3.metric("중복 행", f"{df.duplicated().sum():,} 개")

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()

    st.subheader("📈 총승객수 통계 요약")
    col4, col5, col6 = st.columns(3)
    col4.metric("최대 총승객수", f"{df['총승객수'].max():,.0f} 명")
    col5.metric("최소 총승객수", f"{df['총승객수'].min():,.0f} 명")
    col6.metric("평균 총승객수", f"{df['총승객수'].mean():,.0f} 명")

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()

    st.subheader("🏆 역명별 총승객수 상위 3개 역")
    top3 = df.groupby("SBWY_STNS_NM")["총승객수"].sum().sort_values(ascending=False).head(3)
    cols = st.columns(3)
    for idx, (station, total) in enumerate(top3.items()):
        cols[idx].metric(f"{idx + 1}위. {station}", f"{total:,.0f} 명")

    st.markdown("<br>", unsafe_allow_html=True)
    st.divider()

    df["역명(호선명)"] = df["SBWY_STNS_NM"] + "(" + df["SBWY_ROUT_LN_NM"] + ")"
    grouped = df.groupby("역명(호선명)", as_index=False)[["GTON_TNOPE", "GTOFF_TNOPE", "총승객수"]].sum()
    top10 = grouped.sort_values(by="총승객수", ascending=False).head(10)

    st.subheader("📊 상위 10개 역 총승객수 현황")
    fig, ax1 = plt.subplots(figsize=(14, 7))
    x = np.arange(len(top10))
    bars = ax1.bar(x, top10["총승객수"], width=0.6, color="skyblue", label="총승객수")
    ax1.set_xticks(x)
    ax1.set_xticklabels(top10["역명(호선명)"], rotation=45, ha="right")
    ax1.set_ylabel("총승객수")
    ax1.set_title(f"{selected_date.strftime('%Y-%m-%d')} 서울 지하철 상위 10개 역 총승객수")
    ax1.yaxis.grid(True, linestyle="--", alpha=0.7)
    ax1.legend()

    for bar in bars:
        height = bar.get_height()
        ax1.text(
            bar.get_x() + bar.get_width() / 2.0,
            height,
            f"{height:,.0f}",
            ha="center",
            va="bottom",
            fontsize=9
        )

    plt.tight_layout()
    st.pyplot(fig)

    st.markdown("<br>", unsafe_allow_html=True)

    with st.expander("상위 10개 역 상세 데이터 표 보기"):
        st.dataframe(top10, use_container_width=True)
