import streamlit as st
import yfinance as yf
import pandas as pd
import altair as alt
from datetime import datetime

# --- PAGE CONFIG ---
st.set_page_config(page_title="Institutional Equity Model", layout="wide")

# --- INITIALIZE CORE SESSION STATES ---
if "watchlist" not in st.session_state:
    st.session_state.watchlist = ["PLTR", "AAPL", "MSFT", "NVDA"]

if "active_ticker" not in st.session_state:
    st.session_state.active_ticker = "PLTR"

# --- ARABIC VERSE (OPENING TOP) ---
st.markdown(
    '<div style="text-align: right; direction: rtl; font-size: 24px; font-weight: 500; margin-bottom: 20px; color: #0f172a;">'
    '﴿ الَّذِينَ يُنْفِقُونَ أَمْوَالَهُمْ بِاللَّيْلِ وَالنَّهَارِ سِرّاً وَعَلَانِيَةً فَلَهُمْ أَجْرُهُمْ عِنْدَ رَبِّهِم *وَلَا خَوْفٌ عَلَيْهِمْ وَلَا هُمْ يَحْزَنُونَ ﴾ [البقرة: 274]'
    '</div>', 
    unsafe_allow_html=True
)

# Custom CSS for professional UI
st.markdown("""
    <style>
    .main { background-color: #f8fafc; color: #1e293b; }
    
    /* Optimized Metric Cards to prevent text truncation */
    div[data-testid="stMetric"] { 
        background-color: #ffffff; 
        border: 1px solid #e2e8f0; 
        padding: 14px 16px !important; 
        border-radius: 12px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    }
    div[data-testid="stMetricLabel"] { 
        color: #64748b !important; 
        font-weight: 700 !important;
        font-size: 11px !important;
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }
    div[data-testid="stMetricValue"] { 
        color: #0f172a !important; 
        font-size: 22px !important; 
        font-weight: 700 !important;
        white-space: nowrap !important;
    }
    
    /* Elegant Accounting Tables */
    .stTable { background-color: #ffffff; border-radius: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.02); }
    thead tr th {
        background-color: #0f172a !important;
        color: #ffffff !important;
        padding: 10px 14px !important;
        font-size: 12px !important;
        font-weight: 600 !important;
        letter-spacing: 0.03em;
    }
    tbody tr td { 
        color: #334155 !important; 
        font-size: 13px !important; 
        padding: 8px 14px !important;
    }
    tbody tr:nth-child(even) { background-color: #f8fafc; }
    
    section[data-testid="stSidebar"] { background-color: #ffffff !important; border-right: 1px solid #e2e8f0; }
    
    /* Custom Styling to highlight Summary Row Blocks inside Expanders */
    .summary-metric-row {
        background-color: #f1f5f9;
        padding: 10px 15px;
        border-radius: 8px;
        border-left: 4px solid #0f172a;
        font-weight: 600;
        color: #0f172a;
        margin-bottom: 10px;
    }
    
    /* Portal Customizations */
    div[data-parent-key="add_wl_input"] div[data-testid="stWidgetLabel"] p {
        color: #ea580c !important;
        font-weight: 700 !important;
        font-size: 12px !important;
    }
    div[data-parent-key="add_wl_input"] div[data-testid="stTextInputRootElement"] {
        border: 2px solid #f97316 !important;
        background-color: #fff7ed !important;
        border-radius: 8px !important;
    }
    
    /* Corporate Profile Box Styling */
    .profile-box {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 20px;
        margin-top: 15px;
        margin-bottom: 5px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.02);
    }
    </style>
    """, unsafe_allow_html=True)

# --- DATA ENGINE ---
@st.cache_data(ttl=3600)
def fetch_data(symbol):
    ticker = yf.Ticker(symbol)
    return ticker.info

# --- SIDEBAR: CONTROLS ---
with st.sidebar:
    st.title("🏛️ Model Controls")
    
    ticker_symbol = st.text_input("ENTER TICKER FOR MODEL", value=st.session_state.active_ticker).upper()
    if ticker_symbol != st.session_state.active_ticker:
        st.session_state.active_ticker = ticker_symbol
        st.rerun()
    
    st.divider()
    
    val_method = st.selectbox(
        "VALUATION METHOD",
        options=["Earnings (P/E)", "Sales (P/S)"],
        help="Choose whether to value based on bottom-line EPS or top-line Revenue."
    )
    
    st.divider()

    try:
        info = fetch_data(st.session_state.active_ticker)
        raw_pe = info.get('trailingPE') or 30.0
        raw_ps = info.get('priceToSalesTrailing12Months') or 5.0
        current_multiple = raw_pe if val_method == "Earnings (P/E)" else raw_ps
    except:
        current_multiple = 25.0
        info = {}

    st.subheader("2. Growth Assumptions (%)")
    g_bull = st.slider("Bull Growth", 0, 100, 25) / 100
    g_base = st.slider("Base Growth", 0, 100, 15) / 100
    g_bear = st.slider("Bear Growth", -20, 100, 5) / 100

    st.divider()

    st.subheader(f"3. Exit {val_method} Multiples")
    m_bull = st.number_input("Bull Multiple", value=float(current_multiple * 1.5), format="%.2f")
    m_base = st.number_input("Base Multiple (Industry)", value=float(current_multiple), format="%.2f")
    m_bear = st.number_input("Bear Multiple", value=float(current_multiple * 0.7), format="%.2f")
    
    st.divider()
    
    st.subheader("Watchlist Management")
    new_wl_ticker = st.text_input(
        "SECURE WATCHLIST PORTAL", 
        value="", 
        placeholder="Enter Ticker (e.g. GOOG)...",
        key="add_wl_input"
    ).upper().strip()
    
    st.write("") 
    col_add, col_clear = st.columns(2)
    with col_add:
        if st.button("Add Ticker", use_container_width=True) and new_wl_ticker:
            if new_wl_ticker not in st.session_state.watchlist:
                st.session_state.watchlist.append(new_wl_ticker)
                st.toast(f"{new_wl_ticker} added to watchlist!")
                st.rerun()
    with col_clear:
        if st.button("Clear All", use_container_width=True):
            st.session_state.watchlist = []
            st.rerun()

# --- MAIN DISPLAY SPLIT ---
main_col, wl_col = st.columns([3, 1])

with main_col:
    st.title(f"Institutional Valuation Analysis: {st.session_state.active_ticker}")

    try:
        ticker_obj = yf.Ticker(st.session_state.active_ticker)
        if not info:
            info = ticker_obj.info
            
        with st.spinner('Accessing Market Feed...'):
            price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose') or 0.0
            mkt_cap = info.get('marketCap', 0)
            shares = info.get('sharesOutstanding', 1)
            rev_ttm = info.get('totalRevenue', 0)
            eps_ttm = info.get('trailingEps', 0.0)
            sector = info.get('sector', 'N/A')
            
            # Profile parameters
            corp_name = info.get('longName') or st.session_state.active_ticker
            biz_summary = info.get('longBusinessSummary') or "Corporate operational summary currently unavailable."
            hq_city = info.get('city', 'N/A')
            hq_state = info.get('state', '')
            hq_country = info.get('country', 'N/A')
            corp_web = info.get('website') or "N/A"
            full_employees = info.get('fullTimeEmployees')

        # Clean Metric Summary Row
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("LIVE PRICE", f"${price:,.2f}")
        col2.metric("MKT CAP", f"${mkt_cap/1e9:.2f}B")
        col3.metric("VALUATION BASIS", "P/E" if "Earnings" in val_method else "P/S")
        col4.metric("SECTOR", sector)

        # --- COMPANY PROFILE PANEL ---
        st.markdown(f"""
        <div class="profile-box">
            <h4 style="margin-top:0px; margin-bottom:12px; color:#0f172a; font-weight:700; font-size:15px; letter-spacing:0.02em;">
                CORPORATE PROFILE: {corp_name.upper()}
            </h4>
            <div style="font-size:13px; color:#475569; line-height:1.6; margin-bottom:15px; text-align:justify;">
                {biz_summary}
            </div>
            <hr style="border:0; border-top:1px solid #e2e8f0; margin-bottom:12px;">
            <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:15px; font-size:12px; color:#64748b; font-weight:500;">
                <div>HQ LOCATION: <span style="color:#1e293b; font-weight:600;">{hq_city}{', ' + hq_state if hq_state else ''}, {hq_country}</span></div>
                <div>FULL-TIME EMPLOYEES: <span style="color:#1e293b; font-weight:600;">{f"{full_employees:,}" if full_employees else "N/A"}</span></div>
                <div>URL: <a href="{corp_web}" target="_blank" style="color:#2563eb; font-weight:600; text-decoration:none;">{corp_web}</a></div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # --- VALUATION PROJECTION ENGINE ---
        def run_projection_engine(growth_rate, exit_multiple, method):
            years = [2026, 2027, 2028, 2029, 2030]
            data_points = []
            proj_rev = rev_ttm
            proj_eps = eps_ttm if eps_ttm > 0 else (rev_ttm * 0.10 / shares) 

            for i, year in enumerate(years):
                proj_rev *= (1 + growth_rate)
                proj_eps *= (1 + growth_rate)
                target_price = proj_eps * exit_multiple if "Earnings" in method else (proj_rev * exit_multiple) / shares
                years_out = i + 1
                cagr = ((target_price / price)**(1/years_out) - 1) * 100 if price > 0 else 0

                data_points.append({
                    "Year": year,
                    "Proj. Revenue ($M)": proj_rev / 1e6,
                    "Proj. EPS": proj_eps,
                    "Exit Multiple": exit_multiple,
                    "Price Target": target_price,
                    "Ann. ROI": cagr
                })
            return data_points

        raw_base = run_projection_engine(g_base, m_base, val_method)
        raw_bull = run_projection_engine(g_bull, m_bull, val_method)
        raw_bear = run_projection_engine(g_bear, m_bear, val_method)

        def to_display_table(raw_list):
            formatted_rows = []
            for item in raw_list:
                formatted_rows.append({
                    "Year": item["Year"],
                    "Proj. Revenue ($M)": f"${item['Proj. Revenue ($M)']:,.1f}M",
                    "Proj. EPS": f"${item['Proj. EPS']:,.2f}",
                    "Exit Multiple": f"{item['Exit Multiple']}x",
                    "Price Target": f"${item['Price Target']:,.2f}",
                    "Ann. ROI": f"{item['Ann. ROI']:.1f}%"
                })
            return pd.DataFrame(formatted_rows)

        st.divider()

        # --- SCENARIO TABS ---
        t_base, t_bull, t_bear = st.tabs([" BASE CASE", " BULL CASE", " BEAR CASE"])
        
        with t_base:
            st.subheader("Base Case Scenario (Expected)")
            st.caption(f"Projected {val_method} Growth: {g_base*100:.1f}%")
            st.table(to_display_table(raw_base))
            
        with t_bull:
            st.subheader("Bull Case Scenario (Optimistic)")
            st.caption(f"Projected {val_method} Growth: {g_bull*100:.1f}%")
            st.table(to_display_table(raw_bull))
            
        with t_bear:
            st.subheader("Bear Case Scenario (Conservative)")
            st.caption(f"Projected {val_method} Growth: {g_bear*100:.1f}%")
            st.table(to_display_table(raw_bear))

        # --- SCENARIO CHART ---
        st.write("")
        st.subheader("Scenario Price Target Comparison")
        
        chart_rows = []
        scenarios = [("Bear Case", raw_bear), ("Base Case", raw_base), ("Bull Case", raw_bull)]
        for label, dataset in scenarios:
            for item in dataset:
                chart_rows.append({
                    "Year": f" {item['Year']} ", 
                    "Scenario": label,
                    "Price Target": round(item["Price Target"], 2)
                })
        tidy_df = pd.DataFrame(chart_rows)

        base_chart = alt.Chart(tidy_df).encode(
            x=alt.X('Year:N', title=None, axis=alt.Axis(labelFontSize=13, labelFontWeight='bold', labelColor='#0f172a', labelAngle=0)),
            xOffset=alt.XOffset('Scenario:N', sort=['Bear Case', 'Base Case', 'Bull Case']),
            y=alt.Y('Price Target:Q', axis=None), 
            color=alt.Color('Scenario:N', 
                            scale=alt.Scale(domain=['Bear Case', 'Base Case', 'Bull Case'], 
                                            range=['#ef4444', '#3b82f6', '#10b981']),
                            legend=alt.Legend(title="Valuation Tier", titleFontWeight='bold'))
        ).properties(width=750, height=340)

        finessed_chart = alt.layer(
            base_chart.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4),
            base_chart.mark_text(align='center', baseline='bottom', dy=-5, fontSize=11, fontWeight='bold', color='#1e293b').encode(text=alt.Text('Price Target:Q', format='$.2f'))
        ).configure_view(stroke='transparent')
        
        st.altair_chart(finessed_chart, use_container_width=True)

        # --- FINANCIAL STATEMENTS PORTAL ---
        st.divider()
        st.subheader("🏛️ Historical Financial Statements")
        st.caption("Expand any primary accounting line section to audit deep metadata fields and structural items.")
        
        f_statement_col, f_period_col = st.columns([2, 1])
        with f_statement_col:
            statement_type = st.selectbox(
                "SELECT STATEMENT PROFILE",
                options=["Profit & Loss (P&L)", "Balance Sheet (BS)", "Cash Flow (CF)"],
                index=0,
                key="stmt_type_select"
            )
        with f_period_col:
            period_horizon = st.radio(
                "REPORTING HORIZON",
                options=["Annual", "Quarterly"],
                index=0,
                horizontal=True,
                key="stmt_period_radio"
            )

        with st.spinner("Extracting Corporate Ledger..."):
            try:
                if period_horizon == "Annual":
                    if "Profit & Loss" in statement_type:
                        financial_df = ticker_obj.financials
                    elif "Balance Sheet" in statement_type:
                        financial_df = ticker_obj.balance_sheet
                    else:
                        financial_df = ticker_obj.cashflow
                else:
                    if "Profit & Loss" in statement_type:
                        financial_df = ticker_obj.quarterly_financials
                    elif "Balance Sheet" in statement_type:
                        financial_df = ticker_obj.quarterly_balance_sheet
                    else:
                        financial_df = ticker_obj.quarterly_cashflow

                if financial_df is not None and not financial_df.empty:
                    # Remove dead rows
                    cleaned_df = financial_df.dropna(how='all')
                    
                    if isinstance(cleaned_df.index, pd.MultiIndex):
                        cleaned_df.index = cleaned_df.index.get_level_values(-1)
                    
                    # Formatting dates
                    cleaned_df.columns = [
                        col.strftime('%Y-%m-%d') if isinstance(col, (datetime, pd.Timestamp)) or hasattr(col, 'strftime') 
                        else str(col) for col in cleaned_df.columns
                    ]
                    
                    # Helper scaling core operations
                    def format_val(val):
                        if pd.isna(val) or val == "" or str(val).strip() == "•": return "—"
                        try:
                            num = float(val)
                            if abs(num) < 100 and num != 0: return f"{num:.2f}"
                            return f"${num / 1e6:,.1f}M"
                        except: return str(val)

                    formatted_df = cleaned_df.map(format_val)
                    dates_list = list(formatted_df.columns)

                    # Dynamic category clustering for multi-level breakdowns
                    if "Profit & Loss" in statement_type:
                        structural_map = {
                            "Revenue Streams": ["Total Revenue", "Gross Profit", "Operating Revenue"],
                            "Cost of Revenue": ["Cost Of Revenue"],
                            "Operating Expenditures": ["Operating Income", "Selling General Administrative", "Research And Development", "Operating Expense"],
                            "EBITDA / EBIT Metrics": ["Normalized EBITDA", "EBITDA", "EBIT"],
                            "Taxes & Bottom Line Income": ["Net Income", "Pretax Income", "Tax Provision", "Net Income From Continuing Operation Net Minority Interest"]
                        }
                    elif "Balance Sheet" in statement_type:
                        structural_map = {
                            "Total Assets Base": ["Total Assets", "Total Current Assets", "Net PPE", "Goodwill", "Cash And Cash Equivalents", "Cash Financial Assets"],
                            "Liabilities Overview": ["Total Liabilities Net Minority Interest", "Total Current Liabilities", "Long Term Debt", "Current Debt"],
                            "Equity Base Portfolio": ["Stockholders Equity", "Retained Earnings", "Capital Stock", "Common Stock Equity"]
                        }
                    else:
                        structural_map = {
                            "Operating Actions": ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities", "Net Income"],
                            "Investing Actions & CAPEX": ["Investing Cash Flow", "Capital Expenditure", "Net Investment Purchase And Sale"],
                            "Financing Actions": ["Financing Cash Flow", "Net Long Term Debt Issuance", "Common Stock Issuance"],
                            "Liquidity Rollforward": ["Changes In Cash", "Beginning Cash Position", "End Cash Position", "Free Cash Flow"]
                        }

                    # Render Level 1 Summary Rows with Expandable Breakdowns
                    used_indices = set()
                    for section_title, target_rows in structural_map.items():
                        # Filter to look for matches or near matches present inside data index
                        available_rows = [r for r in target_rows if r in formatted_df.index]
                        
                        if available_rows:
                            # Use the primary row as Level-1 representation summary anchor text
                            primary_idx = available_rows[0]
                            summary_vals = " | ".join([f"**{d}**: {formatted_df.loc[primary_idx, d]}" for d in dates_list[:3]])
                            
                            with st.expander(f"📁 {section_title.upper()} — ({primary_idx}: {summary_vals})"):
                                sub_df = formatted_df.loc[available_rows]
                                st.table(sub_df)
                                for r in available_rows:
                                    used_indices.add(r)
                                    
                    # Miscellaneous / Leftovers fallback loop box
                    leftover_rows = [r for r in formatted_df.index if r not in used_indices]
                    if leftover_rows:
                        with st.expander("📁 SUPPLEMENTARY METRIC ACCOUNTS"):
                            st.table(formatted_df.loc[leftover_rows])
                else:
                    st.warning("No data structural layouts found for this corporate selection.")
            except Exception as statement_err:
                st.error(f"Filing Extraction Link Failure: {statement_err}")

        st.info(f"""
        **Methodology:** This model uses a **{val_method}** approach. Multiples are derived from current market data for {st.session_state.active_ticker}. Annual ROI is calculated as the Compounded Annual Growth Rate (CAGR) from the current price of **${price:,.2f}**.
        """)

    except Exception as e:
        st.error(f"Analysis Error: {e}")

# --- RIGHT SIDEBAR COLUMN: LIVE WATCHLIST ---
with wl_col:
    st.markdown("### Live Watchlist")
    st.caption("Select a ticker to load data into the core projection space.")
    
    if not st.session_state.watchlist:
        st.caption("Watchlist is currently empty.")
    else:
        for symbol in st.session_state.watchlist:
            try:
                w_ticker = yf.Ticker(symbol)
                w_info = w_ticker.info
                
                c_price = w_info.get('currentPrice') or w_info.get('regularMarketPrice') or w_info.get('previousClose') or 0.0
                prev_close = w_info.get('regularMarketPreviousClose') or w_info.get('previousClose') or c_price
                
                delta_nominal = c_price - prev_close
                delta_percent = (delta_nominal / prev_close * 100) if prev_close else 0.0
                
                sign = "▲ " if delta_nominal >= 0 else "▼ "
                color = "#10b981" if delta_nominal >= 0 else "#ef4444"
                
                website = w_info.get('website')
                if website and isinstance(website, str):
                    clean_domain = website.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0]
                    logo_url = f"https://s2.googleusercontent.com/s2/favicons?domain={clean_domain}&sz=32"
                else:
                    logo_url = "https://s2.googleusercontent.com/s2/favicons?domain=yahoo.com&sz=32"
                
                container_box = st.container(border=True)
                with container_box:
                    c_img, c_tkr, c_pricing = st.columns([0.4, 1.2, 1.4])
                    with c_img:
                        st.image(logo_url, width=22)
                    with c_tkr:
                        if st.button(f"{symbol}", key=f"wl_{symbol}", use_container_width=True):
                            st.session_state.active_ticker = symbol
                            st.rerun()
                    with c_pricing:
                        st.markdown(f"""
                        <div style='text-align: right; line-height: 1.1;'>
                            <span style="font-weight:700; font-size:13px; color:#0f172a;">${c_price:,.2f}</span><br>
                            <span style="color:{color}; font-size:11px; font-weight:600;">{sign}{abs(delta_percent):,.2f}%</span>
                        </div>
                        """, unsafe_allow_html=True)
            except:
                pass