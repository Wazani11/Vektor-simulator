import random
from datetime import datetime, timedelta, date, time

import csv
import heapq
import math
import os
import re
import smtplib
from email.message import EmailMessage

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Neighbourhood centres in Amman (lat, lon), cross-checked against Wikipedia / GeoNames-based sources.
# Still approximate (neighbourhoods are areas, not points): good to ~0.5-1 km, not for street-level routing.
ZONES = {
    "عبدون": (31.9540, 35.8820),
    "الشميساني": (31.9650, 35.9060),
    "خلدا": (31.9920, 35.8400),
    "الجبيهة": (32.0155, 35.8960),
    "الصويفية": (31.9539, 35.8650),
    "دابوق": (31.9910, 35.8250),
}
CIRCUITY = 1.3  # straight-line -> estimated road distance


def haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def road_km(a, b):
    return haversine(a, b) * CIRCUITY


st.set_page_config(
    page_title="Vektor AI | Decision Intelligence Engine",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- CSS (RTL + Enterprise look) ----------
st.markdown("""
<style>
    .stApp {direction: rtl;}
    .stApp, .stMarkdown, label, p, h1, h2, h3, h4 {text-align: right;}
    [data-testid="stDataFrame"], .js-plotly-plot {direction: ltr;}
    .main-header {font-size: 2.5rem; font-weight: 800; color: #0F172A; margin-bottom: 0;}
    .sub-header {font-size: 1.1rem; color: #475569; margin-bottom: 2rem;}
    .stTabs [data-baseweb="tab-list"] {gap: 24px;}
    .stTabs [data-baseweb="tab"] {font-size: 1.1rem; font-weight: 600;}
</style>
""", unsafe_allow_html=True)

# ---------- Session state ----------
if "seed" not in st.session_state:
    st.session_state.seed = 42

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## ⚡ VEKTOR AI")
    st.caption("V-OS: Decision Intelligence Operating System")
    st.divider()

    currency = st.selectbox("اختر العملة (Currency)", ["JOD (دينار أردني)", "SAR (ريال سعودي)", "USD ($)"])
    curr = currency.split(" ")[0]

    st.divider()
    st.markdown("### ⚙️ افتراضات النموذج")
    st.caption("كل الأرقام هون تقديرية وقابلة للتعديل حسب بيانات العميل الفعلية.")

    st.markdown("**اللوجستيات**")
    eff_gain = st.slider("توفير تكلفة التوصيل (%)", 5, 40, 22) / 100
    driver_save = st.slider("توفير في عدد السائقين (%)", 0, 40, 16) / 100
    max_batch = st.slider("أقصى عدد طلبات بالرحلة", 1, 5, 2)
    batch_window = st.slider("أقصى وقت انتظار للدمج (دقيقة)", 2, 15, 4)
    merge_radius = st.slider("نصف قطر الدمج (كم)", 0.5, 6.0, 2.0, 0.5)
    speed = st.slider("متوسط سرعة السائق (كم/س)", 15, 50, 25)
    service_min = st.slider("زمن التسليم لكل محطة (دقيقة)", 1, 10, 3)
    sla = st.slider("SLA الموعود للتوصيل (دقيقة من لحظة الطلب)", 20, 60, 35)
    n_sim = st.slider("عدد الطلبات المتزامنة بالمحاكاة", 6, 40, 12)
    drivers = st.slider("السائقين المتاحين للدفعة (وقت الذروة)", 1, 40, 5)
    kitchen = st.selectbox("موقع المطبخ", list(ZONES), index=4, key="kitchen")

    st.markdown("**الطبي**")
    turnover_gap = st.slider("وقت ضائع بين العمليات (%)", 5, 25, 12)
    util_uplift = st.slider("رفع الإشغال المتوقع (نقطة مئوية)", 5, 30, 12)
    util_cap = st.slider("سقف الإشغال الواقعي (%)", 80, 98, 94)

    st.markdown("**تكلفة Vektor**")
    setup_log = st.number_input(f"لوجستيات: تأسيس لمرة واحدة ({curr})", min_value=0, value=3000, step=500)
    fee_log = st.number_input(f"لوجستيات: اشتراك شهري ({curr})", min_value=0, value=800, step=100)
    setup_med = st.number_input(f"طبي (Enterprise): تأسيس لمرة واحدة ({curr})", min_value=0, value=6000, step=500)
    fee_med = st.number_input(f"طبي (Enterprise): اشتراك شهري ({curr})", min_value=0, value=2500, step=100)
    ramp_months = st.slider("أشهر التطبيق قبل بدء الأثر والاشتراك", 0, 6, 2)

    st.divider()
    st.info(
        "يتصل **Vektor** بأنظمة التشغيل (POS / ERP / HIS) "
        "ويطبّق خوارزميات بحوث العمليات لاقتراح القرار الأمثل."
    )


try:  # dev-only status line: set debug = true in secrets to see it
    if st.secrets.get("debug", False):
        _ch = [n for n, k in (("sheet", "leads"), ("email", "smtp")) if k in st.secrets]
        st.sidebar.caption("🔧 قنوات حفظ الـ leads: " + (", ".join(_ch) if _ch else "لا شيء (CSV محلي فقط!)"))
except Exception:
    pass


def roi_block(gross_monthly: float, fee: float, setup: float):
    """Net monthly benefit, first-year ROI and payback. Benefits and fees start after the ramp-up."""
    live = max(12 - ramp_months, 0)
    net_monthly = gross_monthly - fee
    invest = setup + fee * live
    roi = (net_monthly * live - setup) / invest * 100 if invest > 0 else 0
    payback = ramp_months + setup / net_monthly if net_monthly > 0 else None
    return net_monthly, roi, payback


def core_sim(seed, n, kitchen, max_batch, batch_window, merge_radius, speed, service_min, drivers):
    """n simultaneous orders and a limited number of drivers: traditional vs Vektor.
    Every driver must come back to the kitchen before taking the next trip (FIFO dispatch)."""
    rng = random.Random(seed)
    zone, pts, ready = [], [], []
    for _ in range(n):
        z = rng.choice(list(ZONES))
        lat0, lon0 = ZONES[z]
        zone.append(z)
        ready.append(rng.randint(8, 22))
        pts.append((lat0 + rng.uniform(-0.004, 0.004), lon0 + rng.uniform(-0.004, 0.004)))
    kit = ZONES[kitchen]
    trad_d = [road_km(kit, p) for p in pts]

    # Traditional: one order per trip, waits in the queue for the first driver to return
    free = [0.0] * drivers
    trad_eta = [0.0] * n
    for i in sorted(range(n), key=lambda k: ready[k]):
        start = max(ready[i], heapq.heappop(free))
        arrive = start + trad_d[i] / speed * 60
        trad_eta[i] = arrive - ready[i]  # minutes after the order is ready (queue wait included)
        heapq.heappush(free, arrive + service_min + trad_d[i] / speed * 60)

    # Vektor: geo-batches (max hold = batch_window), dispatched to the first free driver
    batches = []
    for i in sorted(range(n), key=lambda k: ready[k]):
        fits = [b for b in batches
                if len(b["idx"]) < max_batch
                and ready[i] - b["first_ready"] <= batch_window
                and road_km(pts[i], b["anchor"]) <= merge_radius]
        if fits:
            min(fits, key=lambda b: road_km(pts[i], b["anchor"]))["idx"].append(i)
        else:
            batches.append({"idx": [i], "first_ready": ready[i], "anchor": pts[i]})
    batches.sort(key=lambda b: max(ready[i] for i in b["idx"]))

    free = [0.0] * drivers
    trip_of, stop_of, eta_v, routes, trip_rows, vek_km = {}, {}, {}, [], [], 0.0
    for k, b in enumerate(batches, 1):
        ready_at = max(ready[i] for i in b["idx"])
        depart = max(ready_at, heapq.heappop(free))
        left, cur, t, dist, path = list(b["idx"]), kit, depart, 0.0, []
        while left:
            j = min(left, key=lambda q: road_km(cur, pts[q]))
            leg = road_km(cur, pts[j])
            dist += leg
            t += leg / speed * 60
            eta_v[j] = round(t - ready[j], 1)
            trip_of[j], stop_of[j] = k, len(path) + 1
            t += service_min
            cur = pts[j]
            left.remove(j)
            path.append(j)
        back = road_km(cur, kit)
        dist += back
        t += back / speed * 60
        heapq.heappush(free, t)
        vek_km += dist
        routes.append((k, path))
        trip_rows.append({"رحلة": f"#{k}", "عدد الطلبات": len(path), "المسافة (كم)": round(dist, 1),
                          "انتظار سائق (د)": round(depart - ready_at, 1), "المدة (دقيقة)": round(t - depart, 1)})
    return dict(zone=zone, pts=pts, ready=ready, kit=kit, trip_of=trip_of, stop_of=stop_of, eta_v=eta_v,
                routes=routes, trip_rows=trip_rows, vek_km=vek_km, trad_d=trad_d, trad_eta=trad_eta)


MC_RUNS = 200


@st.cache_data(show_spinner=False)
def mc_summary(n, kitchen, max_batch, batch_window, merge_radius, speed, service_min, sla, drivers):
    """Average over many random rounds, so headline numbers don't depend on one lucky sample."""
    ks, ok_t, ok_v, eta_t, eta_v, total = [], 0, 0, 0.0, 0.0, 0
    for s in range(MC_RUNS):
        r = core_sim(10_000 + s, n, kitchen, max_batch, batch_window, merge_radius, speed, service_min, drivers)
        ks.append(1 - r["vek_km"] / max(2 * sum(r["trad_d"]), 1e-9))
        for i in range(n):
            ok_t += r["ready"][i] + r["trad_eta"][i] <= sla
            ok_v += r["ready"][i] + r["eta_v"][i] <= sla
            eta_t += r["trad_eta"][i]
            eta_v += r["eta_v"][i]
            total += 1
    return dict(km_save=sum(ks) / len(ks), sla_trad=ok_t / total, sla_vek=ok_v / total,
                eta_trad=eta_t / total, eta_vek=eta_v / total)


# ---------- Header ----------
st.markdown('<p class="main-header">⚡ Vektor Decision Intelligence Simulator</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">محاكاة أثر القرارات التشغيلية المثلى — بالأرقام وبافتراضات واضحة وقابلة للتعديل.</p>', unsafe_allow_html=True)

tab1, tab2 = st.tabs(["🚚 Vektor Logistics", "🏥 Vektor Health"])

# =====================================================
# Logistics
# =====================================================
with tab1:
    st.subheader("تحسين أسطول التوصيل ودمج الطلبات (Smart Batching & Dispatch)")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        daily_orders = st.number_input("عدد الطلبات اليومية", 50, 10000, 450, 50)
    with c2:
        num_drivers = st.number_input("عدد السائقين المتاحين", 5, 500, 25, 5)
    with c3:
        cost_per_order = st.number_input(f"متوسط تكلفة التوصيل للطلب ({curr})", 0.5, 50.0, 1.5, 0.25)
    with c4:
        late_rate = st.slider("نسبة الطلبات المتأخرة حالياً (%)", 5, 45, 18)

    new_cost = cost_per_order * (1 - eff_gain)
    monthly_savings = daily_orders * (cost_per_order - new_cost) * 30
    mc = mc_summary(n_sim, kitchen, max_batch, batch_window, merge_radius, speed, service_min, sla, drivers)
    # simulated change in SLA compliance applied to the client's current late rate
    new_late = max(0.0, round(late_rate + (mc["sla_trad"] - mc["sla_vek"]) * 100, 1))
    saved_drivers = int(num_drivers * driver_save)
    net_m, roi, payback = roi_block(monthly_savings, fee_log, setup_log)

    st.divider()
    st.markdown("### 📊 الأثر المالي والتشغيلي المتوقع")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("التوفير الشهري (إجمالي)", f"{monthly_savings:,.0f} {curr}", f"{int(eff_gain*100)}% كفاءة")
    m2.metric("صافي التوفير الشهري", f"{net_m:,.0f} {curr}", f"بعد اشتراك {fee_log:,.0f}")
    m3.metric("ROI السنة الأولى", f"{roi:,.0f}%")
    m4.metric("فترة الاسترداد", f"{payback:.1f} شهر" if payback else "غير محققة")

    m5, m6 = st.columns(2)
    m5.metric("نسبة التأخير المتوقعة (من المحاكاة)", f"{new_late}%", f"{new_late - late_rate:+.1f}%", delta_color="inverse")
    m6.metric("توفير في طاقة الأسطول", f"{saved_drivers} سائق", "نفس حجم الطلبات")

    st.divider()
    st.markdown("### 🧠 محاكاة حية لتوزيع الطلبات المتزامنة")
    if st.button("🔄 تشغيل محاكاة جديدة"):
        st.session_state.seed = random.randint(1, 10_000)
        st.toast("تم احتساب توزيع جديد!", icon="⚡")

    res = core_sim(st.session_state.seed, n_sim, kitchen, max_batch, batch_window, merge_radius, speed, service_min, drivers)
    kit, pts, ready, eta_v = res["kit"], res["pts"], res["ready"], res["eta_v"]
    routes, trip_rows, vek_km, trad_d = res["routes"], res["trip_rows"], res["vek_km"], res["trad_d"]
    trad_km = 2 * sum(trad_d)  # one driver per order, round trip
    km_save = 1 - vek_km / max(trad_km, 1e-9)

    orders = pd.DataFrame({
        "رقم الطلب": [f"ORD-{101 + i}" for i in range(n_sim)],
        "المنطقة": res["zone"],
        "جهوزية المطبخ (دقيقة)": ready,
        "قرار Vektor": [f"⚡ رحلة #{res['trip_of'][i]} · محطة {res['stop_of'][i]}" for i in range(n_sim)],
        "ETA تقليدي (د)": [round(x, 1) for x in res["trad_eta"]],
        "ETA Vektor (د)": [eta_v[i] for i in range(n_sim)],
        "ضمن SLA": ["✅" if ready[i] + eta_v[i] <= sla else "❌" for i in range(n_sim)],
        "_t": [res["trip_of"][i] for i in range(n_sim)],
        "_s": [res["stop_of"][i] for i in range(n_sim)],
    })
    table = orders.sort_values(["_t", "_s"]).drop(columns=["_t", "_s"])
    avg_trad, avg_vek = orders["ETA تقليدي (د)"].mean(), orders["ETA Vektor (د)"].mean()

    g1, g2, g3, g4 = st.columns(4)
    g1.metric("مسافة الأسطول (تقليدي)", f"{trad_km:,.1f} كم")
    g2.metric("مسافة الأسطول (Vektor)", f"{vek_km:,.1f} كم", f"-{km_save:.0%}", delta_color="inverse")
    g3.metric("عدد الرحلات", f"{len(routes)} بدل {n_sim}")
    g4.metric("متوسط التسليم بعد الجهوزية", f"{avg_vek:.1f} د", f"{avg_vek - avg_trad:+.1f} د", delta_color="inverse")
    st.caption("أرقام الجولة الحالية فقط. الأرقام الثابتة أدناه متوسط " + str(MC_RUNS) + " جولة عشوائية.")

    q1, q2, q3 = st.columns(3)
    q1.metric(f"الالتزام بـ SLA ({sla} د): تقليدي", f"{mc['sla_trad']:.0%}")
    q2.metric(f"الالتزام بـ SLA ({sla} د): Vektor", f"{mc['sla_vek']:.0%}",
              f"{(mc['sla_vek'] - mc['sla_trad']) * 100:+.1f} نقطة")
    q3.metric("توفير المسافة (متوسط)", f"{mc['km_save']:.0%}")
    st.info(f"💬 صياغة العرض (محسوبة من المحاكاة، {n_sim} طلب مقابل {drivers} سائق): توفير {mc['km_save']:.0%} من كيلومترات التوصيل، "
            f"مع التزام {mc['sla_vek']:.0%} من الطلبات بوعد {sla} دقيقة "
            f"(التشغيل التقليدي: {mc['sla_trad']:.0%})، وبأقصى انتظار {batch_window} دقائق للدمج.")
    st.caption(f"للمقارنة: افتراض التوفير المالي بالقائمة الجانبية {eff_gain:.0%}.")
    if len(routes) > drivers:
        st.caption(f"⏳ {len(routes)} رحلة مقابل {drivers} سائق: الرحلات الزائدة بتنتظر أول سائق بيرجع للمطبخ "
                   f"(التقليدي: {n_sim} رحلة بنفس السائقين).")

    # Map
    palette = px.colors.qualitative.Bold
    fig_map = go.Figure()
    for n, path in routes:
        col = palette[(n - 1) % len(palette)]
        coords = [kit] + [pts[j] for j in path] + [kit]
        labels = ["المطبخ"] + [f"{orders.at[j, 'رقم الطلب']} · {orders.at[j, 'المنطقة']} · {eta_v[j]} د"
                               for j in path] + ["عودة للمطبخ"]
        fig_map.add_trace(go.Scattermap(
            lat=[c[0] for c in coords], lon=[c[1] for c in coords], mode="lines+markers",
            line=dict(width=3, color=col), marker=dict(size=9, color=col),
            hovertext=labels, hoverinfo="text", name=f"رحلة #{n}"))
    fig_map.add_trace(go.Scattermap(
        lat=[kit[0]], lon=[kit[1]], mode="markers+text", marker=dict(size=18, color="#0F172A"),
        text=["🍳 المطبخ"], textposition="top right", hoverinfo="skip", name="المطبخ"))
    all_lat = [p[0] for p in pts] + [kit[0]]
    all_lon = [p[1] for p in pts] + [kit[1]]
    fig_map.update_layout(
        map=dict(style="open-street-map", zoom=10.5,
                 center=dict(lat=sum(all_lat) / len(all_lat), lon=sum(all_lon) / len(all_lon))),
        margin=dict(l=0, r=0, t=0, b=0), height=520, legend=dict(orientation="h"))
    st.plotly_chart(fig_map, width="stretch")
    st.caption("المسافات = خط مستقيم × 1.3 كتقدير للطرق، وخطوط الخريطة مستقيمة مش مسارات فعلية. "
               "الطابور مُنمذج: كل سائق لازم يرجع للمطبخ قبل ما ياخد رحلة جديدة.")

    t_col, c_col = st.columns([3, 2])
    with t_col:
        st.dataframe(table, width="stretch", hide_index=True)
        with st.expander("ملخص الرحلات"):
            st.dataframe(pd.DataFrame(trip_rows), width="stretch", hide_index=True)
        st.download_button("⬇️ تنزيل الجدول (CSV)", table.to_csv(index=False).encode("utf-8-sig"),
                           "vektor_dispatch.csv", "text/csv")
    with c_col:
        comp = pd.DataFrame({
            "النظام": ["التقليدي", "Vektor"],
            "التكلفة الشهرية": [daily_orders * cost_per_order * 30, daily_orders * new_cost * 30 + fee_log],
        })
        fig = px.bar(comp, x="النظام", y="التكلفة الشهرية", color="النظام",
                     title=f"التكلفة الشهرية ({curr}) شامل اشتراك Vektor",
                     color_discrete_sequence=["#94A3B8", "#2563EB"])
        st.plotly_chart(fig, width="stretch")

# =====================================================
# Health
# =====================================================
with tab2:
    st.subheader("جدولة غرف العمليات وتعظيم الإشغال (OR & Asset Optimization)")

    h1, h2, h3, h4 = st.columns(4)
    with h1:
        num_rooms = st.number_input("عدد غرف العمليات / الأجهزة", 1, 50, 6, 1)
    with h2:
        op_hours = st.number_input("ساعات العمل اليومية للغرفة", 4, 24, 10, 1)
    with h3:
        no_show = st.slider("نسبة الإلغاء / عدم الحضور (%)", 5, 35, 16)
    with h4:
        margin_hr = st.number_input(f"هامش الربح التشغيلي للساعة ({curr})", 20, 2000, 120, 10)

    cur_util = max(0, 100 - no_show - turnover_gap)
    opt_util = min(util_cap, cur_util + util_uplift)
    opt_util = max(opt_util, cur_util)  # never worse than current
    hours_month = num_rooms * op_hours * 26
    cur_rev = hours_month * cur_util / 100 * margin_hr
    opt_rev = hours_month * opt_util / 100 * margin_hr
    extra_m = opt_rev - cur_rev
    net_hm, roi_h, payback_h = roi_block(extra_m, fee_med, setup_med)

    st.divider()
    st.markdown("### 📊 العائد المتوقع للمستشفى / المركز")
    a1, a2, a3, a4 = st.columns(4)
    a1.metric("الإشغال الحالي", f"{cur_util}%", "هدر في الساعات", delta_color="off")
    a2.metric("الإشغال مع Vektor", f"{opt_util}%", f"+{opt_util - cur_util} نقطة")
    a3.metric("هامش ربح إضافي شهري", f"{extra_m:,.0f} {curr}")
    a4.metric("هامش ربح إضافي سنوي", f"{extra_m * 12:,.0f} {curr}")

    b1, b2, b3 = st.columns(3)
    b1.metric("صافي الشهري بعد الاشتراك", f"{net_hm:,.0f} {curr}")
    b2.metric("ROI السنة الأولى", f"{roi_h:,.0f}%")
    b3.metric("فترة الاسترداد", f"{payback_h:.1f} شهر" if payback_h else "غير محققة")

    st.divider()
    st.markdown("### 🗓️ محاكاة جدولة غرفة واحدة خلال شفت (مربوطة بالمدخلات)")

    start = datetime.combine(date.today(), time(8, 0))
    H = float(op_hours)
    cur_busy = H * cur_util / 100
    opt_extra = H * (opt_util - cur_util) / 100
    turn = H * turnover_gap / 100
    waste = max(0.0, H - cur_busy)

    def seg(task, offset, hours, status):
        s = start + timedelta(hours=offset)
        return dict(Task=task, Start=s, Finish=s + timedelta(hours=max(hours, 0.01)), Status=status)

    rows, t = [], 0.0
    for hrs, st_ in [(cur_busy * 0.5, "عملية مجدولة"), (waste, "وقت ضائع / إلغاء مفاجئ"), (cur_busy * 0.5, "عملية مجدولة")]:
        rows.append(seg("تقليدي", t, hrs, st_)); t += hrs

    # Sterilization fits only in the time left after all surgeries, so both bars end at H
    remaining = max(0.0, H - cur_busy - opt_extra)
    t = 0.0
    for hrs, st_ in [(cur_busy * 0.5, "عملية مجدولة"), (remaining / 2, "تعقيم قياسي"),
                     (opt_extra, "عملية مضافة (Smart Overbooking)"), (remaining / 2, "تعقيم قياسي"),
                     (cur_busy * 0.5, "عملية مجدولة")]:
        rows.append(seg("مع Vektor", t, hrs, st_)); t += hrs

    fig_g = px.timeline(
        pd.DataFrame(rows), x_start="Start", x_end="Finish", y="Task", color="Status",
        title=f"استغلال الغرفة خلال {op_hours} ساعات",
        color_discrete_map={
            "عملية مجدولة": "#2563EB",
            "وقت ضائع / إلغاء مفاجئ": "#EF4444",
            "تعقيم قياسي": "#CBD5E1",
            "عملية مضافة (Smart Overbooking)": "#10B981",
        },
    )
    fig_g.update_yaxes(autorange="reversed")
    st.plotly_chart(fig_g, width="stretch")

# =====================================================
# Lead capture
# =====================================================
LEAD_FIELDS = ["الوقت", "الاسم", "الشركة", "القطاع", "التواصل", "ملاحظات", "ملخص المحاكاة"]
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def valid_contact(c: str) -> bool:
    c = c.strip()
    return bool(EMAIL_RE.fullmatch(c)) or len(re.sub(r"\D", "", c)) >= 9


def neutralize(v) -> str:
    """Stop spreadsheet formula injection (=, @, +cmd, -cmd) in stored values."""
    v = str(v).strip()
    if v[:1] in ("=", "@") or (v[:1] in ("+", "-") and not v[1:].replace(" ", "").isdigit()):
        return "'" + v
    return v


def save_lead(lead: dict) -> list:
    """Try every configured channel; return the channels that succeeded."""
    row = [neutralize(lead[k]) for k in LEAD_FIELDS]
    done = []
    try:  # 1) local CSV backup (ephemeral on most cloud hosts)
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "leads_backup.csv")
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            if new:
                w.writerow(LEAD_FIELDS)
            w.writerow(row)
        done.append("csv")
    except Exception as e:
        print("[LEAD] csv failed:", e)
    try:  # 2) Google Sheet
        if "gcp_service_account" in st.secrets and "leads" in st.secrets:
            import gspread
            gc = gspread.service_account_from_dict(dict(st.secrets["gcp_service_account"]))
            gc.open_by_url(st.secrets["leads"]["sheet_url"]).sheet1.append_row(row, value_input_option="RAW")
            done.append("sheet")
    except Exception as e:
        print("[LEAD] sheet failed:", e)
    try:  # 3) Email notification
        if "smtp" in st.secrets:
            cfg = st.secrets["smtp"]
            msg = EmailMessage()
            msg["Subject"] = "Vektor lead: " + " ".join(lead["الشركة"].split())[:80]
            msg["From"], msg["To"] = cfg["user"], cfg["to"]
            if EMAIL_RE.fullmatch(lead["التواصل"].strip()):
                msg["Reply-To"] = lead["التواصل"].strip()
            msg.set_content("\n".join(f"{k}: {lead[k]}" for k in LEAD_FIELDS))
            with smtplib.SMTP_SSL(cfg["host"], int(cfg.get("port", 465)), timeout=15) as s:
                s.login(cfg["user"], cfg["password"])
                s.send_message(msg)
            done.append("email")
    except Exception as e:
        print("[LEAD] email failed:", e)
    return done


st.divider()
st.markdown("## 📅 احجز ديمو مخصص")
st.caption("خلّينا نشغّل Vektor على أرقامك الفعلية ونطلعلك دراسة جدوى واضحة.")

if st.session_state.get("lead_sent"):
    st.success("وصلنا طلبك، رح نتواصل معك قريباً. شكراً! 🙏")
else:
    with st.form("lead_form"):
        f1, f2 = st.columns(2)
        name = f1.text_input("الاسم *", max_chars=80, key="lead_name")
        company = f2.text_input("الشركة / المستشفى *", max_chars=120, key="lead_company")
        sector = f1.selectbox("القطاع *", ["لوجستيات وتوصيل طعام", "مطاعم وكلاود كتشن", "مستشفى",
                                           "مركز طبي / عيادات", "قطاع آخر"], key="lead_sector")
        contact = f2.text_input("واتساب أو إيميل *", max_chars=120, key="lead_contact",
                                placeholder="+9627XXXXXXXX أو name@company.com")
        notes = st.text_area("شو أكبر تحدي تشغيلي عندك؟ (اختياري)", max_chars=500, key="lead_notes")
        consent = st.checkbox("أوافق على التواصل معي بخصوص الديمو وتخزين بياناتي لهذا الغرض.", key="lead_consent")
        submitted = st.form_submit_button("📩 احجز الديمو")

    if submitted:
        if not (name.strip() and company.strip() and contact.strip()):
            st.error("عبّي الاسم والشركة ووسيلة التواصل.")
        elif not valid_contact(contact):
            st.error("وسيلة التواصل لازم تكون إيميل صحيح أو رقم واتساب.")
        elif not consent:
            st.error("لازم توافق على التواصل عشان نكمل.")
        else:
            lead = {
                "الوقت": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "الاسم": name, "الشركة": company, "القطاع": sector, "التواصل": contact, "ملاحظات": notes,
                "ملخص المحاكاة": (f"لوجستيات: توفير شهري {monthly_savings:,.0f} {curr}, ROI {roi:,.0f}% | "
                                  f"طبي: هامش إضافي شهري {extra_m:,.0f} {curr}, ROI {roi_h:,.0f}%"),
            }
            channels = save_lead(lead)
            st.session_state.lead_sent = True
            if not {"sheet", "email"} & set(channels):
                print("[LEAD] WARNING: no remote channel succeeded, lead only in:", channels)
            st.rerun()

st.caption("⚠️ هاي محاكاة تقديرية مبنية على الافتراضات بالقائمة الجانبية، مش ضمان نتائج. النتائج الفعلية بتعتمد على بيانات العميل.")
