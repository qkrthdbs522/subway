import datetime
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import streamlit as st

# 배포 환경(Linux) 한글 폰트 설정
plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

st.set_page_config(page_title="서울시 지하철 승하차 인원 분석 대시보드", layout="wide")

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

# 제목 및 프로젝트 설명서
st.markdown(
    "<h1 style='text-align: center; margin-bottom: 0.8rem;'>🚇 서울시 지하철 승하차 인원 분석 대시보드</h1>",
    unsafe_allow_html=True
)

with st.expander("프로젝트 설명서 보기 (클릭해 보세요)"):
    st.markdown(
        """
        <div class='manual-box'>
            <ul>
                <li>본 프로젝트는 서울 열린데이터광장 Open API를 활용하여 서울시 지하철 이용 현황을 분석하고 시각화하는 웹 애플리케이션입니다.</li>
                <li><strong>(1) 역명 호선명 승하차:</strong> 선택한 사용일자(<code>CardSubwayStatsNew</code>) 기준으로 역·노선별 승차 및 하차 인원 데이터를 수집합니다.</li>
                <li>수집된 데이터의 행 수, 결측치, 중복 행 여부를 점검하고, 총승객수(승차 + 하차)의 최대·최소·평균 통계를 산출합니다.</li>
                <li>역명 기준 총승객수 상위 3개 역 순위를 정리하며, 역명(호선명) 기준 상위 10개 항목의 총승객수 막대그래프와 승·하차 추이 선그래프를 함께 제공합니다.</li>
                <li><strong>(2) 시간대별 총승객수:</strong> 입력한 사용년월(<code>CardSubwayTime</code>) 데이터를 조회한 뒤, 해당 월에 존재하는 역명을 선택하여 시간대별 이용 패턴을 분석합니다.</li>
                <li>오전 5시부터 오후 11시(05시~23시)까지 각 시간대의 승차 및 하차 인원을 합산해 시간대별 총승객수를 계산합니다.</li>
                <li>막대그래프 위에 시간대별 승객 수를 표기하여 출퇴근 및 특정 시간대 혼잡도를 직관적으로 비교할 수 있도록 구성했습니다.</li>
                <li>사이드바에서 분석 유형과 조회 조건을 선택하면 메인 화면에 선택 정보와 분석 결과가 즉시 반영됩니다.</li>
                <li>API 응답에 해당 일자·년월의 데이터가 없거나 인증키가 누락된 경우 안내 메시지를 통해 안전한 재입력을 지원합니다.</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.error("README.md 파일에서 더 자세한 설명서를 볼 수 있습니다. (우측 상단의 깃허브 아이콘 클릭)")

# 사이드바 설정
with st.sidebar:
    st.header("🔍 분석 조건 설정")
    
    default_key = st.secrets.get("seoulkey", "")
    api_key = st.text_input("서울 열린데이터광장 인증키", value=default_key, type="password")
    
    st.divider()
    
    analysis_type = st.radio(
        "분석 유형 선택",
        ["(1) 역명 호선명 승하차", "(2) 시간대별 총승객수"]
    )
    
    st.divider()
    
    if analysis_type == "(1) 역명 호선명 승하차":
        selected_date = st.date_input(
            "사용일자를 선택하세요",
            value=datetime.date.today() - datetime.timedelta(days=4),
            max_value=datetime.date.today()
        )
    else:
        default_ym = (datetime.date.today().replace(day=1) - datetime.timedelta(days=1)).strftime("%Y%m")
        use_ym = st.text_input("사용년월 입력 (예: 202610)", value=default_ym, max_chars=6)

# 인증키 누락 확인
if not api_key or api_key.strip() == "":
    st.warning("⚠️ API 인증키가 누락되었습니다. 왼쪽 사이드바에 서울 열린데이터광장 인증키를 입력해 주세요.")
    st.stop()

# ==============================================================================
# 기능 (1) 역명 호선명 승하차 (CardSubwayStatsNew)
# ==============================================================================
if analysis_type == "(1) 역명 호선명 승하차":
    st.markdown(f"### 📅 사용 일자 : {selected_date.strftime('%Y년 %m월 %d일')}")
    st.divider()

    use_ymd = selected_date.strftime("%Y%m%d")
    url = f"http://openapi.seoul.go.kr:8088/{api_key.strip()}/json/CardSubwayStatsNew/1/1000/{use_ymd}"
    
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
    except Exception:
        st.error("API 서버와 통신하는 중 오류가 발생했습니다. 인증키 또는 네트워크 상태를 확인해 주세요.")
        st.stop()

    if "CardSubwayStatsNew" not in data or "row" not in data["CardSubwayStatsNew"] or len(data["CardSubwayStatsNew"]["row"]) == 0:
        st.warning("해당 사용일자의 데이터가 없거나 인증키가 올바르지 않습니다. 사이드바에서 다른 날짜나 인증키를 입력해 주세요.")
    else:
        rows = data["CardSubwayStatsNew"]["row"]
        df = pd.DataFrame(rows)
        df["GTON_TNOPE"] = pd.to_numeric(df["GTON_TNOPE"], errors="coerce")
        df["GTOFF_TNOPE"] = pd.to_numeric(df["GTOFF_TNOPE"], errors="coerce")
        df["총승객수"] = df["GTON_TNOPE"] + df["GTOFF_TNOPE"]

        st.subheader("📊 데이터 기본 정보")
        col1, col2, col3 = st.columns(3)
        col1.metric("총 수집된 역/노선 수", f"{len(df):,} 개")
        col2.metric("결측치", f"{df.isnull().sum().sum():,} 개")
        col3.metric("중복 행", f"{df.duplicated().sum():,} 개")

        st.divider()

        st.subheader("📈 총승객수 통계 요약")
        col4, col5, col6 = st.columns(3)
        col4.metric("최대 총승객수", f"{df['총승객수'].max():,.0f} 명")
        col5.metric("최소 총승객수", f"{df['총승객수'].min():,.0f} 명")
        col6.metric("평균 총승객수", f"{df['총승객수'].mean():,.0f} 명")

        st.divider()

        st.subheader("🏆 역명별 총승객수 상위 3개 역")
        top3 = df.groupby("SBWY_STNS_NM")["총승객수"].sum().sort_values(ascending=False).head(3)
        cols = st.columns(3)
        for idx, (station, total) in enumerate(top3.items()):
            cols[idx].metric(f"{idx + 1}위. {station}", f"{total:,.0f} 명")

        st.divider()

        df["역명(호선명)"] = df["SBWY_STNS_NM"] + "(" + df["SBWY_ROUT_LN_NM"] + ")"
        grouped = df.groupby("역명(호선명)", as_index=False)[["GTON_TNOPE", "GTOFF_TNOPE", "총승객수"]].sum()
        top10 = grouped.sort_values(by="총승객수", ascending=False).head(10)

        st.subheader("📊 상위 10개 역(호선) 총승객수 및 승·하차 추이")
        fig, ax1 = plt.subplots(figsize=(14, 7))
        x = np.arange(len(top10))

        bars = ax1.bar(x, top10["총승객수"], width=0.6, color="skyblue", label="총승객수")
        ax1.set_ylabel("총승객수 (명)")
        ax1.set_ylim(0, top10["총승객수"].max() * 1.15)
        ax1.yaxis.grid(True, linestyle="--", alpha=0.7)

        ax2 = ax1.twinx()
        line1 = ax2.plot(x, top10["GTON_TNOPE"], marker="o", color="darkorange", linewidth=2, label="승차총승객수")
        line2 = ax2.plot(x, top10["GTOFF_TNOPE"], marker="s", color="blue", linewidth=2, label="하차총승객수")
        ax2.set_ylabel("승·하차 승객수 (명)")
        ax2.set_ylim(0, max(top10["GTON_TNOPE"].max(), top10["GTOFF_TNOPE"].max()) * 1.25)

        ax1.set_xticks(x)
        ax1.set_xticklabels(top10["역명(호선명)"], rotation=45, ha="right")
        ax1.set_title(f"[{selected_date.strftime('%Y년 %m월 %d일')}] 역명(호선명) 기준 상위 10개 항목 승하차 현황")

        handles1, labels1 = ax1.get_legend_handles_labels()
        handles2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(handles1 + handles2, labels1 + labels2, loc="upper right")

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

        with st.expander("상위 10개 역 상세 데이터 표 보기"):
            st.dataframe(top10, use_container_width=True)

# ==============================================================================
# 기능 (2) 시간대별 총승객수 (CardSubwayTime)
# ==============================================================================
else:
    if len(use_ym) != 6 or not use_ym.isdigit():
        st.warning("⚠️ 사용년월을 YYYYMM 형식의 6자리 숫자로 입력해 주세요. (예: 202610)")
        st.stop()

    url_time = f"http://openapi.seoul.go.kr:8088/{api_key.strip()}/json/CardSubwayTime/1/1000/{use_ym}"
    
    try:
        response = requests.get(url_time, timeout=10)
        data_time = response.json()
    except Exception:
        st.error("API 서버와 통신하는 중 오류가 발생했습니다. 인증키 또는 네트워크 상태를 확인해 주세요.")
        st.stop()

    if "CardSubwayTime" not in data_time or "row" not in data_time["CardSubwayTime"] or len(data_time["CardSubwayTime"]["row"]) == 0:
        st.warning("해당 사용년월의 데이터가 없거나 인증키가 올바르지 않습니다. 사이드바에서 다른 년월(예: 202610)을 입력해 주세요.")
    else:
        rows_time = data_time["CardSubwayTime"]["row"]
        df_time = pd.DataFrame(rows_time)

        # 역명 컬럼 자동 탐색 (SUB_STA_NM, SBWY_STNS_NM, STTN 등 모두 자동 인식)
        possible_cols = ["SUB_STA_NM", "SBWY_STNS_NM", "STTN", "STATN_NM"]
        station_col = next((c for c in possible_cols if c in df_time.columns), None)
        if station_col is None:
            # 컬럼명 후보가 없으면 '서울역'이나 '강남'이 포함된 문자열 컬럼을 자동 선택
            for c in df_time.columns:
                if df_time[c].astype(str).str.contains("서울역|강남|홍대입구").any():
                    station_col = c
                    break
        if station_col is None:
            station_col = df_time.columns[2]

        station_list = sorted(df_time[station_col].dropna().astype(str).unique())
        
        with st.sidebar:
            selected_station = st.selectbox("분석할 역명을 선택하세요", station_list)

        st.markdown(f"### 🕒 사용 년월 : {use_ym[:4]}년 {use_ym[4:]}월 | 선택 역명 : {selected_station}")
        st.divider()

        station_df = df_time[df_time[station_col].astype(str) == selected_station].copy()

        # 오전 5시(05시) ~ 오후 11시(23시) 승하차 합산 계산 (모든 API 컬럼명 양식 자동 호환)
        hourly_totals = []
        for h in range(5, 24):
            on_candidates = [
                f"HR_{h}_GET_ON_NOPE", f"HR_{h}_GET_ON_TNOPE",
                f"HR_{h:02d}_GET_ON_NOPE", f"HR_{h:02d}_GET_ON_TNOPE"
            ]
            off_candidates = [
                f"HR_{h}_GET_OFF_NOPE", f"HR_{h}_GET_OFF_TNOPE",
                f"HR_{h:02d}_GET_OFF_NOPE", f"HR_{h:02d}_GET_OFF_TNOPE"
            ]

            on_col = next((c for c in on_candidates if c in station_df.columns), None)
            off_col = next((c for c in off_candidates if c in station_df.columns), None)

            on_val = pd.to_numeric(station_df[on_col], errors="coerce").sum() if on_col else 0
            off_val = pd.to_numeric(station_df[off_col], errors="coerce").sum() if off_col else 0
            hourly_totals.append(on_val + off_val)

        result_df = pd.DataFrame({
            "시간대": [f"{h:02d}시" for h in range(5, 24)],
            "총승객수": hourly_totals
        })

        max_row = result_df.loc[result_df["총승객수"].idxmax()]
        col1, col2, col3 = st.columns(3)
        col1.metric("월간 총승객수 (05~23시)", f"{result_df['총승객수'].sum():,.0f} 명")
        col2.metric("최대 혼잡 시간대", f"{max_row['시간대']}")
        col3.metric("최대 시간대 승객수", f"{max_row['총승객수']:,.0f} 명")

        st.divider()
        st.subheader(f"📊 {selected_station}역 시간대별 총승객수 현황 (05시 ~ 23시)")

        fig, ax = plt.subplots(figsize=(14, 6))
        bars = ax.bar(result_df["시간대"], result_df["총승객수"], color="cornflowerblue", width=0.65, label="시간대별 총승객수")
        ax.set_xlabel("시간대")
        ax.set_ylabel("총승객수 (명)")
        ax.set_title(f"[{use_ym[:4]}년 {use_ym[4:]}월] {selected_station}역 시간대별(05시~23시) 승하차 총승객수")
        ax.set_ylim(0, result_df["총승객수"].max() * 1.15 if result_df["총승객수"].max() > 0 else 10)
        ax.yaxis.grid(True, linestyle="--", alpha=0.7)
        ax.legend()

        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                height,
                f"{height:,.0f}",
                ha="center",
                va="bottom",
                fontsize=8
            )

        plt.tight_layout()
        st.pyplot(fig)

        with st.expander("시간대별 승객수 상세 데이터 표 보기"):
            st.dataframe(result_df, use_container_width=True)
