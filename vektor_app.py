import csv
import heapq
import io
import json
import math
import os
import random
import re
import smtplib
from datetime import datetime, timedelta, date, time
from email.message import EmailMessage

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Neighbourhood centres by country and city (lat, lon)
COUNTRIES = {
    "Jordan": {
        "name": ("الأردن", "Jordan"),
        "cities": {
            "Amman": {
                "name": ("عمّان", "Amman"),
                "zones": {
                    "Abdoun": ((31.9540, 35.8820), ("عبدون", "Abdoun")),
                    "Shmeisani": ((31.9650, 35.9060), ("الشميساني", "Shmeisani")),
                    "Khalda": ((31.9920, 35.8400), ("خلدا", "Khalda")),
                    "Jubeiha": ((32.0155, 35.8960), ("الجبيهة", "Jubeiha")),
                    "Sweifieh": ((31.9539, 35.8650), ("الصويفية", "Sweifieh")),
                    "Dabouq": ((31.9910, 35.8250), ("دابوق", "Dabouq")),
                },
                "default_kitchen": "Sweifieh",
            },
            "Irbid": {
                "name": ("إربد", "Irbid"),
                "zones": {
                    "Al Jamaa": ((32.5360, 35.8550), ("حي الجامعة", "Al Jamaa")),
                    "Al Hussain": ((32.5560, 35.8500), ("الحي الشرقي / الحسين", "Al Hussain")),
                    "Al Quds": ((32.5410, 35.8690), ("شارع القدس", "Al Quds")),
                    "Al Barha": ((32.5620, 35.8400), ("البارحة", "Al Barha")),
                    "Aydoun": ((32.5120, 35.8580), ("إيدون", "Aydoun")),
                },
                "default_kitchen": "Al Jamaa",
            },
            "Zarqa": {
                "name": ("الزرقاء", "Zarqa"),
                "zones": {
                    "New Zarqa": ((32.0830, 36.0980), ("الزرقاء الجديدة", "New Zarqa")),
                    "Al Russeifa": ((32.0180, 36.0460), ("الرصيفة", "Al Russeifa")),
                    "Al Hashimiyah": ((32.1330, 36.1120), ("الهاشمية", "Al Hashimiyah")),
                    "Al Ghuwairiyah": ((32.0650, 36.0920), ("الغويرية", "Al Ghuwairiyah")),
                },
                "default_kitchen": "New Zarqa",
            },
            "Aqaba": {
                "name": ("العقبة", "Aqaba"),
                "zones": {
                    "Al Mahdood": ((29.5450, 35.0150), ("المحدود", "Al Mahdood")),
                    "Al Alamiyah": ((29.5580, 35.0250), ("العالمية", "Al Alamiyah")),
                    "Al Shati Aqaba": ((29.5260, 35.0020), ("الشاطئ", "Al Shati")),
                    "Al Shalalah": ((29.5320, 35.0120), ("الشلالة", "Al Shalalah")),
                },
                "default_kitchen": "Al Shati Aqaba",
            },
        },
    },
    "Saudi Arabia": {
        "name": ("المملكة العربية السعودية", "Saudi Arabia"),
        "cities": {
            "Riyadh": {
                "name": ("الرياض", "Riyadh"),
                "zones": {
                    "Al Olaya": ((24.6867, 46.6873), ("العليا", "Al Olaya")),
                    "Al Malqa": ((24.7945, 46.5855), ("الملقا", "Al Malqa")),
                    "Al Yasmin": ((24.8169, 46.645), ("الياسمين", "Al Yasmin")),
                    "Al Nakheel": ((24.7383, 46.6135), ("النخيل", "Al Nakheel")),
                    "Al Sulaimaniyah": ((24.6983, 46.7053), ("السليمانية", "Al Sulaimaniyah")),
                    "Hittin": ((24.7602, 46.5907), ("حطين", "Hittin")),
                    "Al Rawdah Riyadh": ((24.7361, 46.7733), ("الروضة", "Al Rawdah")),
                },
                "default_kitchen": "Al Olaya",
            },
            "Jeddah": {
                "name": ("جدة", "Jeddah"),
                "zones": {
                    "Al Rawdah": ((21.5568, 39.1533), ("الروضة", "Al Rawdah")),
                    "Al Hamra": ((21.5198, 39.1561), ("الحمراء", "Al Hamra")),
                    "Al Shati": ((21.6057, 39.1064), ("الشاطئ", "Al Shati")),
                    "Al Salamah": ((21.5966, 39.1494), ("السلامة", "Al Salamah")),
                    "Al Nahdah": ((21.6187, 39.1314), ("النهضة", "Al Nahdah")),
                    "Al Zahra": ((21.5912, 39.1357), ("الزهراء", "Al Zahra")),
                },
                "default_kitchen": "Al Rawdah",
            },
            "Makkah": {
                "name": ("مكة المكرمة", "Makkah"),
                "zones": {
                    "Al Aziziyah": ((21.4186, 39.8542), ("العزيزية", "Al Aziziyah")),
                    "Al Shawqiyah": ((21.3869, 39.7956), ("الشوقية", "Al Shawqiyah")),
                    "Al Awali": ((21.3103, 39.9348), ("العوالي", "Al Awali")),
                    "Al Naseem Makkah": ((21.3841, 39.8672), ("النسيم", "Al Naseem")),
                    "Al Zahir": ((21.4459, 39.7955), ("الزاهر", "Al Zahir")),
                },
                "default_kitchen": "Al Aziziyah",
            },
            "Madinah": {
                "name": ("المدينة المنورة", "Madinah"),
                "zones": {
                    "Al Haram": ((24.4672, 39.6111), ("المنطقة المركزية", "Al Haram")),
                    "Al Uyun": ((24.513, 39.5919), ("العيون", "Al Uyun")),
                    "Quba": ((24.4390, 39.6170), ("قباء", "Quba")),
                    "Al Azhari": ((24.4550, 39.5750), ("الأزهري", "Al Azhari")),
                    "Sultana": ((24.4820, 39.5880), ("سلطانة", "Sultana")),
                },
                "default_kitchen": "Sultana",
            },
            "Dammam": {
                "name": ("الدمام", "Dammam"),
                "zones": {
                    "Al Faisaliyah": ((26.3884, 50.0668), ("الفيصلية", "Al Faisaliyah")),
                    "Al Shati Al Sharqi": ((26.4752, 50.1292), ("الشاطئ الشرقي", "Al Shati Al Sharqi")),
                    "Al Murjan": ((26.4750, 50.1300), ("المرجان", "Al Murjan")),
                    "Al Rakah": ((26.3550, 50.1850), ("الراكة", "Al Rakah")),
                    "Al Mazruiyah": ((26.4434, 50.1237), ("المزروعية", "Al Mazruiyah")),
                    "Uhud": ((26.4153, 50.0376), ("أحد", "Uhud")),
                },
                "default_kitchen": "Al Faisaliyah",
            },
            "Khobar": {
                "name": ("الخبر", "Khobar"),
                "zones": {
                    "Al Ulaya Khobar": ((26.2987, 50.179), ("العليا", "Al Ulaya")),
                    "Al Aqrabiyah": ((26.2981, 50.1897), ("العقربية", "Al Aqrabiyah")),
                    "Al Corniche": ((26.3032, 50.224), ("الكورنيش", "Al Corniche")),
                    "Al Thuqbah": ((26.273, 50.1915), ("الثقبة", "Al Thuqbah")),
                    "Al Hizam Al Thahabi": ((26.3184, 50.2039), ("الحزام الذهبي", "Al Hizam Al Thahabi")),
                },
                "default_kitchen": "Al Ulaya Khobar",
            },
            "Dhahran": {
                "name": ("الظهران", "Dhahran"),
                "zones": {
                    "Al Doha": ((26.3220, 50.1550), ("الدوحة", "Al Doha")),
                    "Al Dana": ((26.3050, 50.1450), ("الدانة", "Al Dana")),
                    "Al Qusoor": ((26.3477, 50.1508), ("القصور", "Al Qusoor")),
                    "Al Jamiah": ((26.3426, 50.1267), ("الجامعة", "Al Jamiah")),
                },
                "default_kitchen": "Al Doha",
            },
            "Taif": {
                "name": ("الطائف", "Taif"),
                "zones": {
                    "Al Hawiyah": ((21.4326, 40.4832), ("الحوية", "Al Hawiyah")),
                    "Shihar": ((21.2529, 40.4132), ("شهار", "Shihar")),
                    "Al Faisaliyah Taif": ((21.2975, 40.4191), ("الفيصلية", "Al Faisaliyah")),
                    "Al Shifa": ((21.0706, 40.31), ("الشفا", "Al Shifa")),
                    "Al Qamarah": ((21.2777, 40.429), ("القمرية", "Al Qamarah")),
                },
                "default_kitchen": "Shihar",
            },
            "Tabuk": {
                "name": ("تبوك", "Tabuk"),
                "zones": {
                    "Al Muruj": ((28.4150, 36.5550), ("المروج", "Al Muruj")),
                    "Al Worood": ((28.4136, 36.5777), ("الورود", "Al Worood")),
                    "Al Sulaimaniyah Tabuk": ((28.4056, 36.5739), ("السليمانية", "Al Sulaimaniyah")),
                    "Al Masif": ((28.4250, 36.5450), ("المصيف", "Al Masif")),
                },
                "default_kitchen": "Al Muruj",
            },
            "Abha": {
                "name": ("أبها", "Abha"),
                "zones": {
                    "Al Mahalah": ((18.2450, 42.5550), ("المحالة", "Al Mahalah")),
                    "Al Manhal": ((18.2218, 42.5137), ("المنهل", "Al Manhal")),
                    "Al Rabwah Abha": ((18.2058, 42.5264), ("الربوة", "Al Rabwah")),
                    "Al Sadd": ((18.2169, 42.4937), ("السد", "Al Sadd")),
                },
                "default_kitchen": "Al Manhal",
            },
            "Khamis Mushait": {
                "name": ("خميس مشيط", "Khamis Mushait"),
                "zones": {
                    "Al Raqi": ((18.3253, 42.7516), ("الراقي", "Al Raqi")),
                    "Al Hussam": ((18.3050, 42.7150), ("الحسام", "Al Hussam")),
                    "Al Khaldiyah Khamis": ((18.3035, 42.7277), ("الخالدية", "Al Khaldiyah")),
                    "Um Sarar": ((18.3250, 42.7450), ("أم سرار", "Um Sarar")),
                },
                "default_kitchen": "Al Raqi",
            },
            "Buraidah": {
                "name": ("بريدة", "Buraidah"),
                "zones": {
                    "Al Iskan": ((26.3849, 43.9454), ("الإسكان", "Al Iskan")),
                    "Al Safra": ((26.3673, 43.9505), ("الصفراء", "Al Safra")),
                    "Al Nahdah Buraidah": ((26.4067, 43.9384), ("النهضة", "Al Nahdah")),
                    "Al Rayyan Buraidah": ((26.3961, 43.9081), ("الريان", "Al Rayyan")),
                },
                "default_kitchen": "Al Iskan",
            },
            "Hail": {
                "name": ("حائل", "Hail"),
                "zones": {
                    "Al Nuqrah": ((27.4691, 41.6667), ("النقرة", "Al Nuqrah")),
                    "Al Jameyeen": ((27.5250, 41.7050), ("الجامعيين", "Al Jameyeen")),
                    "Al Sababah": ((27.5207, 41.6461), ("الصبابة", "Al Sababah")),
                    "Al Wusaita": ((27.517, 41.6723), ("الوسيطاء", "Al Wusaita")),
                },
                "default_kitchen": "Al Nuqrah",
            },
            "Al-Ahsa": {
                "name": ("الأحساء (الهفوف)", "Al-Ahsa (Hofuf)"),
                "zones": {
                    "Al Hofuf": ((25.3650, 49.5850), ("الهفوف", "Al Hofuf")),
                    "Al Mubarraz": ((25.4150, 49.5750), ("المبرز", "Al Mubarraz")),
                    "Al Khalidiyah Ahsa": ((25.3393, 49.5848), ("الخالدية", "Al Khalidiyah")),
                    "Al Sulaimaniyah Ahsa": ((25.378, 49.5987), ("السليمانية", "Al Sulaimaniyah")),
                },
                "default_kitchen": "Al Hofuf",
            },
            "Jubail": {
                "name": ("الجبيل", "Jubail"),
                "zones": {
                    "Al Fanateer": ((27.1350, 49.5450), ("الفناتير", "Al Fanateer")),
                    "Al Deffi": ((27.1150, 49.5250), ("الدفي", "Al Deffi")),
                    "Jalmudah": ((27.1676, 49.5213), ("جلمودة", "Jalmudah")),
                    "Al Huwailat": ((27.0996, 49.572), ("الحويلات", "Al Huwailat")),
                },
                "default_kitchen": "Al Fanateer",
            },
            "Yanbu": {
                "name": ("ينبع", "Yanbu"),
                "zones": {
                    "Yanbu Al Sinaiyah": ((23.9950, 38.2250), ("ينبع الصناعية", "Yanbu Industrial")),
                    "Al Bandariyah": ((24.0850, 38.0650), ("البندرية", "Al Bandariyah")),
                    "Al Nakhil Yanbu": ((24.09, 38.1119), ("النخيل", "Al Nakhil")),
                    "Al Shati Yanbu": ((24.0808, 38.0323), ("الشاطئ", "Al Shati")),
                },
                "default_kitchen": "Yanbu Al Sinaiyah",
            },
            "Jazan": {
                "name": ("جازان", "Jazan"),
                "zones": {
                    "Al Rawdah Jazan": ((16.9123, 42.5742), ("الروضة", "Al Rawdah")),
                    "Al Shati Jazan": ((16.9163, 42.5452), ("الشاطئ", "Al Shati")),
                    "Al Suways": ((16.8604, 42.5984), ("السويس", "Al Suways")),
                    "Al Safa Jazan": ((16.886, 42.566), ("الصفا", "Al Safa")),
                },
                "default_kitchen": "Al Rawdah Jazan",
            },
            "Najran": {
                "name": ("نجران", "Najran"),
                "zones": {
                    "Al Faisaliyah Najran": ((17.5303, 44.2042), ("الفيصلية", "Al Faisaliyah")),
                    "Al Fahd": ((17.5772, 44.2279), ("الفهد", "Al Fahd")),
                    "Al Areesah": ((17.5568, 44.3044), ("العريسة", "Al Areesah")),
                    "Al Athaybah": ((17.5693, 44.2485), ("الأثايبة", "Al Athaybah")),
                },
                "default_kitchen": "Al Faisaliyah Najran",
            },
            "Al-Baha": {
                "name": ("الباحة", "Al-Baha"),
                "zones": {
                    "Al Zafir": ((20.0150, 41.4650), ("الظفير", "Al Zafir")),
                    "Raghadan": ((20.0250, 41.4550), ("رغدان", "Raghadan")),
                    "Bani Farwah": ((20.0050, 41.4750), ("بني فروة", "Bani Farwah")),
                },
                "default_kitchen": "Al Zafir",
            },
            "Sakaka": {
                "name": ("سكاكا", "Sakaka"),
                "zones": {
                    "Al Aziziyah Sakaka": ((29.9481, 40.1863), ("العزيزية", "Al Aziziyah")),
                    "Al Muhammadiyyah": ((29.9451, 40.1947), ("المحمدية", "Al Muhammadiyyah")),
                    "Qara": ((29.9350, 40.2150), ("قارا", "Qara")),
                },
                "default_kitchen": "Al Aziziyah Sakaka",
            },
            "Arar": {
                "name": ("عرعر", "Arar"),
                "zones": {
                    "Al Musa'idiyah": ((30.9728, 41.0066), ("المساعدية", "Al Musa'idiyah")),
                    "Al Aziziyah Arar": ((30.9923, 41.0177), ("العزيزية", "Al Aziziyah")),
                    "Al Jawharah Arar": ((30.9472, 41.0052), ("الجوهرة", "Al Jawharah")),
                },
                "default_kitchen": "Al Musa'idiyah",
            },
        },
    },
}
CITIES = {city_id: city_data for country in COUNTRIES.values() for city_id, city_data in country["cities"].items()}
ZONES = {z: data[0] for c in CITIES.values() for z, data in c["zones"].items()}
ZONE_NAMES = {z: data[1] for c in CITIES.values() for z, data in c["zones"].items()}
CURRENCIES = {"JOD": ("دينار أردني", "Jordanian dinar"), "SAR": ("ريال سعودي", "Saudi riyal"),
              "USD": ("دولار أمريكي", "US dollar")}
SECTORS = {
    "logistics": ("لوجستيات وتوصيل طعام", "Logistics & food delivery"),
    "restaurants": ("مطاعم وكلاود كتشن", "Restaurants & cloud kitchens"),
    "hospital": ("مستشفى", "Hospital"),
    "clinic": ("مركز طبي / عيادات", "Medical center / clinics"),
    "mobility": ("مدارس / باصات نقل", "Schools / bus fleets"),
    "other": ("قطاع آخر", "Other sector"),
}
CIRCUITY = 1.3  # straight-line -> estimated road distance

# Brand Colors (Vektor AI V-OS)
COLOR_PRIMARY = "#6366F1"
COLOR_ACCENT = "#10B981"
COLOR_TRAD = "#94A3B8"
COLOR_WASTE = "#EF4444"

# ---------- Translations: key -> (Arabic, English) ----------
TXT = {
    "subtitle": ("محاكاة أثر القرارات التشغيلية المثلى — بالأرقام وبافتراضات واضحة وقابلة للتعديل.",
                 "Simulating the impact of optimal operational decisions — with real numbers and transparent, adjustable assumptions."),
    "currency": ("اختر العملة", "Currency"),
    "assump_h": ("### ⚙️ افتراضات النموذج", "### ⚙️ Model assumptions"),
    "assump_note": ("كل الأرقام هون تقديرية وقابلة للتعديل حسب بيانات العميل الفعلية.",
                    "All figures here are estimates; adjust them to the client's actual data."),
    "sb_log": ("🚚 إعدادات اللوجستيات", "🚚 Logistics settings"),
    "eff_gain": ("توفير تكلفة التوصيل (%)", "Delivery cost savings (%)"),
    "driver_save": ("توفير في عدد السائقين (%)", "Driver headcount savings (%)"),
    "max_batch": ("أقصى عدد طلبات بالرحلة", "Max orders per trip"),
    "batch_window": ("أقصى وقت انتظار للدمج (دقيقة)", "Max hold time for batching (min)"),
    "merge_radius": ("نصف قطر الدمج (كم)", "Batching radius (km)"),
    "speed": ("متوسط سرعة السائق (كم/س)", "Average driver speed (km/h)"),
    "service_min": ("زمن التسليم لكل محطة (دقيقة)", "Handover time per stop (min)"),
    "sla": ("SLA الموعود للتوصيل (دقيقة من لحظة الطلب)", "Promised delivery SLA (min from order time)"),
    "sla_help": ("الافتراضي محسوب لهالمدينة: الوقت اللي بيحققه 80% من الطلبات بتشغيل تقليدي بدون نقص سائقين. استبدله بوعد التوصيل الفعلي للعميل.",
                 "The default is computed for this city: the time 80% of orders meet in a traditional operation with no driver shortage. Replace it with the client's actual delivery promise."),
    "zones_note": ("مواقع الأحياء مراكز تقريبية للأحياء، وليست عناوين دقيقة.", "Zone locations are approximate area centers, not exact addresses."),
    "n_sim": ("عدد الطلبات المتزامنة بالمحاكاة", "Simultaneous orders in simulation"),
    "drivers": ("السائقين المتاحين للدفعة (وقت الذروة)", "Drivers available for the batch (peak time)"),
    "country": ("الدولة", "Country"),
    "city": ("المدينة", "City"),
    "kitchen": ("موقع التحميل (Pick-up)", "Pick-up location"),
    "sb_med": ("🏥 إعدادات المستشفيات", "🏥 Healthcare settings"),
    "turnover_gap": ("وقت ضائع بين العمليات (%)", "Turnover gap between procedures (%)"),
    "util_uplift": ("رفع الإشغال المتوقع (نقطة مئوية)", "Expected utilization uplift (percentage points)"),
    "util_cap": ("سقف الإشغال الواقعي (%)", "Realistic utilization cap (%)"),
    "sb_cost": ("💰 تسعير Vektor وفترة التطبيق", "💰 Vektor pricing & ramp-up"),
    "setup_log": ("لوجستيات: تأسيس لمرة واحدة ({c})", "Logistics: one-time setup ({c})"),
    "fee_log": ("لوجستيات: اشتراك شهري ({c})", "Logistics: monthly subscription ({c})"),
    "setup_med": ("طبي (Enterprise): تأسيس لمرة واحدة ({c})", "Healthcare (Enterprise): one-time setup ({c})"),
    "fee_med": ("طبي (Enterprise): اشتراك شهري ({c})", "Healthcare (Enterprise): monthly subscription ({c})"),
    "setup_bus": ("باصات: تأسيس لمرة واحدة ({c})", "School buses: one-time setup ({c})"),
    "fee_bus": ("باصات: اشتراك شهري ({c})", "School buses: monthly subscription ({c})"),
    "ramp": ("أشهر التطبيق قبل بدء الأثر والاشتراك", "Implementation months before impact and fees start"),
    "about": ("يتصل **Vektor** بأنظمة التشغيل (POS / ERP / HIS) ويطبّق خوارزميات بحوث العمليات لاقتراح القرار الأمثل.",
              "**Vektor** connects to your operating systems (POS / ERP / HIS) and applies operations-research "
              "algorithms to recommend the optimal decision."),
    "debug": ("🔧 قنوات حفظ الـ leads: {ch}", "🔧 Lead storage channels: {ch}"),
    "debug_none": ("لا شيء (CSV محلي فقط!)", "none (local CSV only!)"),
    # logistics tab
    "log_sub": ("تحسين أسطول التوصيل ودمج الطلبات (Smart Batching & Dispatch)",
                "Delivery fleet optimization & smart order batching and dispatch"),
    "inp_card_h": ("#### 1️⃣ المدخلات التشغيلية لمنشأتك", "#### 1️⃣ Your operational inputs"),
    "daily_orders": ("عدد الطلبات اليومية", "Daily orders"),
    "num_drivers": ("عدد السائقين في الأسطول", "Drivers in fleet"),
    "cost_per_order": ("متوسط تكلفة التوصيل للطلب ({c})", "Average delivery cost per order ({c})"),
    "late_rate": ("نسبة الطلبات المتأخرة حالياً (%)", "Current late-order rate (%)"),
    "fin_h": ("#### 2️⃣ الأثر المالي والتشغيلي المتوقع", "#### 2️⃣ Expected financial & operational impact"),
    "m_gross": ("التوفير الشهري (إجمالي)", "Monthly savings (gross)"),
    "m_gross_d": ("{p}% كفاءة", "{p}% efficiency"),
    "m_net": ("صافي التوفير الشهري", "Net monthly savings"),
    "m_net_d": ("بعد اشتراك {fee}", "after {fee} subscription"),
    "roi": ("ROI السنة الأولى", "First-year ROI"),
    "payback": ("فترة الاسترداد", "Payback period"),
    "payback_v": ("{x:.1f} شهر", "{x:.1f} months"),
    "payback_none": ("غير محققة", "Not reached"),
    "late_exp": ("نسبة التأخير المتوقعة (من المحاكاة)", "Expected late-order rate (from simulation)"),
    "fleet_saved": ("توفير في طاقة الأسطول", "Fleet capacity saved"),
    "fleet_saved_v": ("{n} سائق", "{n} drivers"),
    "fleet_saved_d": ("نفس حجم الطلبات", "same order volume"),
    "sim_h": ("#### 3️⃣ المحاكاة الحية لتوزيع الطلبات والخريطة", "#### 3️⃣ Live dispatch simulation & map"),
    "sim_btn": ("🔄 تشغيل محاكاة جديدة", "🔄 Run a new simulation"),
    "sim_toast": ("تم احتساب توزيع جديد!", "New dispatch calculated!"),
    "c_order": ("رقم الطلب", "Order"),
    "c_zone": ("المنطقة", "Zone"),
    "c_ready": ("جهوزية الطلب (دقيقة)", "Order ready (min)"),
    "c_decision": ("قرار Vektor", "Vektor decision"),
    "c_eta_trad": ("ETA تقليدي (د)", "Traditional ETA (min)"),
    "c_eta_vek": ("ETA Vektor (د)", "Vektor ETA (min)"),
    "c_sla": ("ضمن SLA", "Within SLA"),
    "decision_v": ("⚡ رحلة #{t} · محطة {s}", "⚡ Trip #{t} · stop {s}"),
    "g_trad": ("مسافة الأسطول (تقليدي)", "Fleet distance (traditional)"),
    "g_vek": ("مسافة الأسطول (Vektor)", "Fleet distance (Vektor)"),
    "km_v": ("{x:,.1f} كم", "{x:,.1f} km"),
    "g_trips": ("عدد الرحلات", "Number of trips"),
    "g_trips_v": ("{a} بدل {b}", "{a} instead of {b}"),
    "g_eta": ("متوسط التسليم بعد الجهوزية", "Avg. delivery time after ready"),
    "min_v": ("{x:.1f} د", "{x:.1f} min"),
    "min_d": ("{x:+.1f} د", "{x:+.1f} min"),
    "round_note": ("أرقام الجولة الحالية فقط. الأرقام الثابتة أدناه متوسط {runs} جولة عشوائية.",
                   "The figures above are for the current round only. The stable figures below are the average of {runs} random rounds."),
    "q_trad": ("الالتزام بـ SLA ({sla} د): تقليدي", "SLA compliance ({sla} min): traditional"),
    "q_vek": ("الالتزام بـ SLA ({sla} د): Vektor", "SLA compliance ({sla} min): Vektor"),
    "pts_d": ("{x:+.1f} نقطة", "{x:+.1f} pts"),
    "q_km": ("توفير المسافة (متوسط)", "Distance savings (average)"),
    "pitch": ("💬 صياغة العرض (محسوبة من المحاكاة، {n} طلب مقابل {d} سائق): توفير {km:.0%} من كيلومترات التوصيل، "
              "مع التزام {v:.0%} من الطلبات بوعد {sla} دقيقة (التشغيل التقليدي: {t:.0%})، "
              "وبأقصى انتظار {w} دقائق للدمج.",
              "💬 Pitch wording (computed from the simulation, {n} orders vs {d} drivers): {km:.0%} fewer delivery "
              "kilometers, with {v:.0%} of orders meeting the {sla}-minute promise (traditional operation: {t:.0%}), "
              "and a maximum hold of {w} minutes for batching."),
    "compare_note": ("للمقارنة: افتراض التوفير المالي بالقائمة الجانبية {e:.0%}.",
                     "For comparison: the financial savings assumption in the sidebar is {e:.0%}."),
    "queue_note": ("⏳ {r} رحلة مقابل {d} سائق: الرحلات الزائدة بتنتظر أول سائق بيرجع لموقع التحميل (التقليدي: {n} رحلة بنفس السائقين).",
                   "⏳ {r} trips for {d} drivers: extra trips wait for the first driver to return to the pick-up point "
                   "(traditional: {n} trips with the same drivers)."),
    "kitchen_name": ("موقع التحميل (Pick-up)", "Pick-up Point"),
    "kitchen_label": ("📍 موقع التحميل (Pick-up)", "📍 Pick-up"),
    "back_kitchen": ("عودة لموقع التحميل", "Back to pick-up"),
    "trip_name": ("رحلة #{n}", "Trip #{n}"),
    "hover": ("{o} · {z} · {e} د", "{o} · {z} · {e} min"),
    "map_note": ("المسافات = خط مستقيم × 1.3 كتقدير للطرق، وخطوط الخريطة مستقيمة مش مسارات فعلية. "
                 "الطابور مُنمذج: كل سائق لازم يرجع لموقع التحميل قبل ما ياخد رحلة جديدة.",
                 "Distances = straight line × 1.3 as a road estimate; map lines are straight, not actual road paths. "
                 "The queue is modeled: every driver must return to the pick-up point before taking a new trip."),
    "orders_exp": ("📋 جدول تفاصيل الطلبات وقرارات التوزيع", "📋 Detailed orders & dispatch table"),
    "trips_exp": ("🛣️ ملخص الرحلات", "🛣️ Trip summary"),
    "t_trip": ("رحلة", "Trip"),
    "t_orders": ("عدد الطلبات", "Orders"),
    "t_dist": ("المسافة (كم)", "Distance (km)"),
    "t_wait": ("انتظار سائق (د)", "Driver wait (min)"),
    "t_dur": ("المدة (دقيقة)", "Duration (min)"),
    "download": ("⬇️ تنزيل جدول التوزيع (CSV)", "⬇️ Download dispatch table (CSV)"),
    "sys": ("النظام", "System"),
    "monthly_cost": ("التكلفة الشهرية", "Monthly cost"),
    "sys_trad": ("التقليدي", "Traditional"),
    "cost_title": ("التكلفة الشهرية ({c}) شامل اشتراك Vektor", "Monthly cost ({c}) including Vektor subscription"),
    # upload mode
    "data_mode": ("مصدر بيانات الطلبات", "Order data source"),
    "mode_sim": ("🎲 محاكاة افتراضية", "🎲 Synthetic simulation"),
    "mode_up": ("📂 رفع ملف طلبات فعلي (CSV / Excel)", "📂 Upload an actual orders file (CSV / Excel)"),
    "up_help": ("الأعمدة المطلوبة: `zone` (اسم الحي) أو `lat` و`lon`. اختياري: `order_id` و`ready_min` "
                "(دقائق من لحظة الطلب لحد جهوزية الأكل). التطبيق ما بيحفظ الملف.",
                "Required columns: `zone` (area name) or `lat` and `lon`. Optional: `order_id` and `ready_min` "
                "(minutes from order to food ready). The app does not save the file."),
    "dl_tpl": ("📥 تنزيل قالب جاهز (CSV)", "📥 Download sample template (CSV)"),
    "up_lbl": ("ملف الطلبات (CSV أو Excel)", "Orders file (CSV or Excel)"),
    "up_prompt": ("ارفع ملف الطلبات لتشغيل الخوارزمية على بياناتك، أو ارجع للمحاكاة الافتراضية.",
                  "Upload an orders file to run the algorithm on your data, or switch back to the synthetic simulation."),
    "up_ok": ("تم تحميل {n} طلب وتشغيل الخوارزمية عليها.", "Loaded {n} orders and ran the optimization."),
    "up_err_empty": ("الملف فاضي.", "The file is empty."),
    "up_err_cols": ("ما لقينا أعمدة مناسبة: لازم `zone` أو (`lat` و`lon`).",
                    "No usable columns: the file needs `zone` or (`lat` and `lon`)."),
    "up_err_read": ("تعذّر قراءة الملف. تأكد إنه CSV أو XLSX سليم.",
                    "Could not read the file. Make sure it is a valid CSV or XLSX."),
    "up_err_xlsx": ("قراءة ملفات Excel بتحتاج مكتبة openpyxl وهي مش مثبتة على هالسيرفر. ارفع الملف بصيغة CSV.",
                    "Reading Excel files needs the openpyxl package, which is not installed on this server. Please upload a CSV."),
    "up_err_norows": ("ما في ولا صف فيه موقع صالح (حي معروف أو إحداثيات).",
                      "No row has a usable location (known area or coordinates)."),
    "up_dropped": ("تم استبعاد {n} طلب لأن موقعه غير معروف (حي غير معروف وبدون إحداثيات صالحة).",
                   "{n} orders were excluded because their location is unknown (unrecognized area and no valid coordinates)."),
    "up_zone_only": ("{n} طلب محدد بالحي فقط، فموقعه تقريبي حول مركز الحي. أضف lat/lon لدقة أعلى.",
                     "{n} orders have an area only, so their location is approximate (around the area center). Add lat/lon for better accuracy."),
    "up_truncated": ("الملف فيه {total} طلب، استخدمنا أول {max} فقط.", "The file has {total} orders; only the first {max} were used."),
    "up_ready_def": ("وقت الجهوزية ناقص أو غير صالح لـ {n} طلب، فاستُخدمت القيمة {d} دقيقة.",
                     "Ready time was missing or invalid for {n} orders; {d} min was used."),
    "up_far": ("بعض الطلبات أبعد من 100 كم عن موقع التحميل. تأكد من الإحداثيات.",
               "Some orders are more than 100 km from the pick-up location. Check the coordinates."),
    "up_few": ("مع {n} طلب فقط، كل طلب بيحرّك النسبة {p:.0f} نقطة، فالأرقام تقريبية. استخدم ملف أكبر (30+ طلب) لنتائج أوثق.",
               "With only {n} orders, each order moves the percentage by {p:.0f} points, so the figures are rough. "
               "Use a larger file (30+ orders) for more reliable results."),
    "k_custom": ("موقع تحميل مخصص (إحداثيات)", "Custom pick-up location (coordinates)"),
    "k_lat": ("خط عرض موقع التحميل (lat)", "Pick-up latitude"),
    "k_lon": ("خط طول موقع التحميل (lon)", "Pick-up longitude"),
    "q_km_one": ("توفير المسافة", "Distance savings"),
    "pitch_client": ("💬 صياغة العرض (على بيانات ملفك، {n} طلب مقابل {d} سائق): توفير {km:.0%} من كيلومترات التوصيل، "
                     "مع التزام {v:.0%} من الطلبات بوعد {sla} دقيقة (التشغيل التقليدي: {t:.0%})، "
                     "وبأقصى انتظار {w} دقائق للدمج.",
                     "💬 Pitch wording (on your uploaded file, {n} orders vs {d} drivers): {km:.0%} fewer delivery "
                     "kilometers, with {v:.0%} of orders meeting the {sla}-minute promise (traditional operation: {t:.0%}), "
                     "and a maximum hold of {w} minutes for batching."),
    # health tab
    "med_sub": ("جدولة غرف العمليات وتعظيم الإشغال (OR & Asset Optimization)",
                "Operating-room scheduling & utilization maximization (OR & asset optimization)"),
    "num_rooms": ("عدد غرف العمليات / الأجهزة", "Operating rooms / major devices"),
    "op_hours": ("ساعات العمل اليومية للغرفة", "Daily operating hours per room"),
    "no_show": ("نسبة الإلغاء / عدم الحضور (%)", "Cancellation / no-show rate (%)"),
    "margin_hr": ("هامش الربح التشغيلي للساعة ({c})", "Operating contribution margin per hour ({c})"),
    "med_h": ("#### 2️⃣ العائد المتوقع للمستشفى / المركز", "#### 2️⃣ Expected return for the hospital / center"),
    "util_cur": ("الإشغال الحالي", "Current utilization"),
    "util_cur_d": ("هدر في الساعات", "wasted hours"),
    "util_opt": ("الإشغال مع Vektor", "Utilization with Vektor"),
    "util_opt_d": ("+{d} نقطة", "+{d} pts"),
    "extra_m": ("هامش ربح إضافي شهري", "Extra monthly margin"),
    "extra_y": ("هامش ربح إضافي سنوي", "Extra annual margin"),
    "net_after": ("صافي الشهري بعد الاشتراك", "Net monthly after subscription"),
    "gantt_h": ("#### 3️⃣ محاكاة جدولة غرفة واحدة خلال شفت", "#### 3️⃣ Single-room schedule simulation over one shift"),
    "task_trad": ("تقليدي", "Traditional"),
    "task_vek": ("مع Vektor", "With Vektor"),
    "st_sched": ("عملية مجدولة", "Scheduled procedure"),
    "st_waste": ("وقت ضائع / إلغاء مفاجئ", "Idle time / sudden cancellation"),
    "st_sterile": ("تعقيم قياسي", "Standard sterilization"),
    "st_added": ("عملية مضافة (Smart Overbooking)", "Added procedure (smart overbooking)"),
    "gantt_title": ("استغلال الغرفة خلال {h} ساعات", "Room utilization over {h} hours"),
    # mobility tab
    "mob_sub": ("تخطيط خطوط باصات المدارس وتجميع نقاط الطلاب (مرحلة تجريبية)",
                "School bus route planning & student stop clustering (Pilot stage)"),
    "mob_pilot": ("🧪 هذا القطاع في المرحلة التجريبية (Pilot) — الأرقام أدناه تقديرية وتحتاج تحققاً بمشروع تجريبي مع المدرسة. الاشتراك والتأسيس افتراضات قابلة للتعديل بالقائمة الجانبية.",
                  "🧪 This vertical is at Pilot stage — figures below are illustrative estimates to be validated in a school pilot. Subscription and setup are adjustable assumptions in the sidebar."),
    "num_buses": ("عدد الباصات الحالي في الأسطول", "Current bus fleet size"),
    "bus_cost_yr": ("التكلفة السنوية للباص الواحد ({c})", "Annual operating cost per bus ({c})"),
    "bus_red": ("نسبة تقليص الباصات المستهدفة (%)", "Target bus reduction (%)"),
    "max_ride": ("أقصى زمن لبقاء الطالب في الباص (دقيقة)", "Max student ride time constraint (min)"),
    "max_ride_help": ("قيد تخطيط يُطبَّق بالمشروع التجريبي. لا يدخل حالياً بحساب التوفير أدناه.",
                      "A planning constraint applied in the pilot project. It does not feed the savings estimate below yet."),
    "mob_h": ("#### 2️⃣ التوفير السنوي التقديري لأسطول المدرسة", "#### 2️⃣ Estimated annual savings for the school fleet"),
    "buses_saved": ("الباصات الموفّرة", "Buses reduced"),
    "buses_saved_v": ("{n} باص", "{n} buses"),
    "buses_after": ("الأسطول بعد التحسين: {n} باص", "Optimized fleet: {n} buses"),
    "mob_save_y": ("التوفير السنوي المقدر", "Estimated annual savings"),
    "mob_save_m": ("التوفير الشهري المقدر", "Estimated monthly savings"),
    "mob_chart_t": ("مقارنة تكلفة الأسطول السنوية ({c}) شاملة اشتراك Vektor", "Annual fleet cost comparison ({c}) including Vektor subscription"),
    # lead form
    "lead_h": ("## 📅 احجز ديمو مخصص", "## 📅 Book a custom demo"),
    "lead_sub": ("خلّينا نشغّل Vektor على أرقامك الفعلية ونطلعلك دراسة جدوى واضحة.",
                 "Let's run Vektor on your actual numbers and give you a clear feasibility study."),
    "lead_sent": ("وصلنا طلبك، رح نتواصل معك قريباً. شكراً! 🙏",
                  "We received your request and will contact you soon. Thank you! 🙏"),
    "f_name": ("الاسم *", "Name *"),
    "f_company": ("الشركة / المستشفى / المدرسة *", "Company / hospital / school *"),
    "f_sector": ("القطاع *", "Sector *"),
    "f_contact": ("واتساب أو إيميل *", "WhatsApp or email *"),
    "f_contact_ph": ("+9627XXXXXXXX أو name@company.com", "+9627XXXXXXXX or name@company.com"),
    "f_notes": ("شو أكبر تحدي تشغيلي عندك؟ (اختياري)", "What is your biggest operational challenge? (optional)"),
    "f_consent": ("أوافق على التواصل معي بخصوص الديمو وتخزين بياناتي لهذا الغرض.",
                  "I agree to be contacted about the demo and to my data being stored for that purpose."),
    "f_submit": ("📩 احجز الديمو", "📩 Book the demo"),
    "err_missing": ("عبّي الاسم والشركة ووسيلة التواصل.", "Please fill in your name, company and contact."),
    "err_contact": ("وسيلة التواصل لازم تكون إيميل صحيح أو رقم واتساب.", "Contact must be a valid email or WhatsApp number."),
    "err_consent": ("لازم توافق على التواصل عشان نكمل.", "Please agree to be contacted to continue."),
    "disclaimer": ("⚠️ هاي محاكاة تقديرية مبنية على الافتراضات بالقائمة الجانبية، مش ضمان نتائج. النتائج الفعلية بتعتمد على بيانات العميل.",
                   "⚠️ This is an estimated simulation based on the assumptions in the sidebar, not a guarantee of results. "
                   "Actual results depend on the client's data."),
}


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

# ---------- Language ----------
_default_lang = 1 if str(st.query_params.get("lang", "ar")).lower() == "en" else 0
with st.sidebar:
    lang_choice = st.radio("🌐 Language / اللغة", ["العربية", "English"], index=_default_lang,
                           horizontal=True, key="lang")
LI = 0 if lang_choice == "العربية" else 1
IS_AR = LI == 0
st.query_params["lang"] = "ar" if IS_AR else "en"


def t(key, **kw):
    s = TXT[key][LI]
    return s.format(**kw) if kw else s


def zn(zone_id):
    return ZONE_NAMES[zone_id][LI]


# ---------- CSS (RTL + Vektor Brand Polish) ----------
RTL_CSS = ".stApp {direction: rtl;} .stApp, .stMarkdown, label, p, h1, h2, h3, h4 {text-align: right;}" if IS_AR else ""
st.markdown(f"""
<style>
    {RTL_CSS}
    [data-testid="stDataFrame"], .js-plotly-plot {{direction: ltr;}}
    .main-header {{font-size: 2.2rem; font-weight: 800; color: #0F172A; margin-bottom: 0;}}
    .sub-header {{font-size: 1.05rem; color: #475569; margin-bottom: 1.5rem;}}
    .stTabs [data-baseweb="tab-list"] {{gap: 18px;}}
    .stTabs [data-baseweb="tab"] {{font-size: 1.05rem; font-weight: 700;}}
    [data-testid="stMetricValue"] {{font-size: 1.65rem; font-weight: 800; color: #0F172A;}}
</style>
""", unsafe_allow_html=True)

if "seed" not in st.session_state:
    st.session_state.seed = 42

# ---------- Clean, Collapsible Sidebar ----------
def run_engine(order_ids, zone, pts, ready, kit, max_batch, batch_window, merge_radius, speed, service_min, drivers):
    n = len(pts)
    trad_d = [road_km(kit, p) for p in pts]

    free = [0.0] * drivers
    trad_eta = [0.0] * n
    for i in sorted(range(n), key=lambda k: ready[k]):
        start = max(ready[i], heapq.heappop(free))
        arrive = start + trad_d[i] / speed * 60
        trad_eta[i] = arrive - ready[i]
        heapq.heappush(free, arrive + service_min + trad_d[i] / speed * 60)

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
        left, cur, tm, dist, path = list(b["idx"]), kit, depart, 0.0, []
        while left:
            j = min(left, key=lambda q: road_km(cur, pts[q]))
            leg = road_km(cur, pts[j])
            dist += leg
            tm += leg / speed * 60
            eta_v[j] = round(tm - ready[j], 1)
            trip_of[j], stop_of[j] = k, len(path) + 1
            tm += service_min
            cur = pts[j]
            left.remove(j)
            path.append(j)
        back = road_km(cur, kit)
        dist += back
        tm += back / speed * 60
        heapq.heappush(free, tm)
        vek_km += dist
        routes.append((k, path))
        trip_rows.append((k, len(path), round(dist, 1), round(depart - ready_at, 1), round(tm - depart, 1)))
    return dict(order_ids=order_ids, zone=zone, pts=pts, ready=ready, kit=kit, trip_of=trip_of, stop_of=stop_of,
                eta_v=eta_v, routes=routes, trip_rows=trip_rows, vek_km=vek_km, trad_d=trad_d, trad_eta=trad_eta)


def core_sim(seed, n, city, kit_coords, max_batch, batch_window, merge_radius, speed, service_min, drivers):
    rng = random.Random(seed)
    city_z = list(CITIES[city]["zones"].keys())
    zone, pts, ready = [], [], []
    for _ in range(n):
        z = rng.choice(city_z)
        lat0, lon0 = ZONES[z]
        zone.append(z)
        ready.append(rng.randint(8, 22))
        pts.append((lat0 + rng.uniform(-0.004, 0.004), lon0 + rng.uniform(-0.004, 0.004)))
    return run_engine([f"ORD-{101 + i}" for i in range(n)], zone, pts, ready, kit_coords,
                      max_batch, batch_window, merge_radius, speed, service_min, drivers)


MC_RUNS = 200


@st.cache_data(show_spinner=False)
def mc_summary(n, city, kit_coords, max_batch, batch_window, merge_radius, speed, service_min, sla, drivers):
    ks, ok_t, ok_v, eta_t, eta_v, total = [], 0, 0, 0.0, 0.0, 0
    for s in range(MC_RUNS):
        r = core_sim(10_000 + s, n, city, kit_coords, max_batch, batch_window, merge_radius, speed, service_min, drivers)
        ks.append(1 - r["vek_km"] / max(2 * sum(r["trad_d"]), 1e-9))
        for i in range(n):
            ok_t += r["ready"][i] + r["trad_eta"][i] <= sla
            ok_v += r["ready"][i] + r["eta_v"][i] <= sla
            eta_t += r["trad_eta"][i]
            eta_v += r["eta_v"][i]
            total += 1
    return dict(km_save=sum(ks) / len(ks), sla_trad=ok_t / total, sla_vek=ok_v / total,
                eta_trad=eta_t / total, eta_vek=eta_v / total)

@st.cache_data(show_spinner=False)
def default_sla(city, kit_coords, runs=120, n=12):
    """Default delivery promise for a city: the time an UNCONSTRAINED traditional operation (a driver for every order)
    meets for 80% of orders, rounded up to 5 minutes. Replace it with the client's real promise."""
    vals = []
    for s in range(runs):
        r = core_sim(10_000 + s, n, city, kit_coords, 2, 4, 2.0, 25, 3, n)
        vals += [r["ready"][i] + r["trad_eta"][i] for i in range(n)]
    vals.sort()
    return int(min(90, max(20, math.ceil(vals[int(0.8 * (len(vals) - 1))] / 5.0) * 5)))


with st.sidebar:
    st.markdown("## ⚡ VEKTOR AI")
    st.caption("V-OS: Decision Intelligence Operating System")
    curr = st.selectbox(t("currency"), list(CURRENCIES), key="currency",
                        format_func=lambda c: f"{c} ({CURRENCIES[c][LI]})")
    st.divider()
    st.markdown(t("assump_h"))
    st.caption(t("assump_note"))

    with st.expander(t("sb_log"), expanded=False):
        eff_gain = st.slider(t("eff_gain"), 5, 40, 22, key="eff_gain") / 100
        driver_save = st.slider(t("driver_save"), 0, 40, 16, key="driver_save") / 100
        max_batch = st.slider(t("max_batch"), 1, 5, 2, key="max_batch")
        batch_window = st.slider(t("batch_window"), 2, 15, 4, key="batch_window")
        merge_radius = st.slider(t("merge_radius"), 0.5, 6.0, 2.0, 0.5, key="merge_radius")
        speed = st.slider(t("speed"), 15, 50, 25, key="speed")
        service_min = st.slider(t("service_min"), 1, 10, 3, key="service_min")
        n_sim = st.slider(t("n_sim"), 6, 40, 12, key="n_sim")
        drivers = st.slider(t("drivers"), 1, 40, 5, key="drivers")
        country = st.selectbox(t("country"), list(COUNTRIES), index=0, key="country", format_func=lambda c: COUNTRIES[c]["name"][LI])
        country_cities = list(COUNTRIES[country]["cities"].keys())
        city = st.selectbox(t("city"), country_cities, index=0, key=f"city_{country}", format_func=lambda c: COUNTRIES[country]["cities"][c]["name"][LI])
        city_zones = list(COUNTRIES[country]["cities"][city]["zones"].keys())
        default_k_idx = city_zones.index(COUNTRIES[country]["cities"][city]["default_kitchen"])
        kitchen = st.selectbox(t("kitchen"), city_zones, index=default_k_idx, key=f"kitchen_{country}_{city}", format_func=zn)
        kit_coords = ZONES[kitchen]
        if st.checkbox(t("k_custom"), key="k_custom_sb"):
            k1, k2 = st.columns(2)
            kit_coords = (
                k1.number_input(t("k_lat"), -90.0, 90.0, float(kit_coords[0]), 0.0001, format="%.5f", key=f"k_lat_sb_{kitchen}"),
                k2.number_input(t("k_lon"), -180.0, 180.0, float(kit_coords[1]), 0.0001, format="%.5f", key=f"k_lon_sb_{kitchen}"),
            )
        sla = st.slider(t("sla"), 20, 90, default_sla(city, tuple(kit_coords)), key=f"sla_{city}", help=t("sla_help"))

    with st.expander(t("sb_med"), expanded=False):
        turnover_gap = st.slider(t("turnover_gap"), 5, 25, 12, key="turnover_gap")
        util_uplift = st.slider(t("util_uplift"), 5, 30, 12, key="util_uplift")
        util_cap = st.slider(t("util_cap"), 80, 98, 94, key="util_cap")

    with st.expander(t("sb_cost"), expanded=False):
        setup_log = st.number_input(t("setup_log", c=curr), min_value=0, value=3000, step=500, key="setup_log")
        fee_log = st.number_input(t("fee_log", c=curr), min_value=0, value=800, step=100, key="fee_log")
        setup_med = st.number_input(t("setup_med", c=curr), min_value=0, value=6000, step=500, key="setup_med")
        fee_med = st.number_input(t("fee_med", c=curr), min_value=0, value=2500, step=100, key="fee_med")
        setup_bus = st.number_input(t("setup_bus", c=curr), min_value=0, value=4000, step=500, key="setup_bus")
        fee_bus = st.number_input(t("fee_bus", c=curr), min_value=0, value=1000, step=100, key="fee_bus")
        ramp_months = st.slider(t("ramp"), 0, 6, 2, key="ramp_months")

    st.divider()
    st.info(t("about"))

try:
    if st.secrets.get("debug", False):
        _ch = [n for n, k in (("sheet", "leads"), ("email", "smtp")) if k in st.secrets]
        st.sidebar.caption(t("debug", ch=", ".join(_ch) if _ch else t("debug_none")))
except Exception:
    pass


def roi_block(gross_monthly: float, fee: float, setup: float):
    live = max(12 - ramp_months, 0)
    net_monthly = gross_monthly - fee
    invest = setup + fee * live
    roi = (net_monthly * live - setup) / invest * 100 if invest > 0 else 0
    payback = ramp_months + setup / net_monthly if net_monthly > 0 else None
    return net_monthly, roi, payback


# ---------- Upload helpers ----------
def zone_lookup(city_id):
    """Zone names (Arabic, English, id) -> zone id, for ONE city. Names repeat across cities, so never match globally."""
    lk = {}
    for zid, (_xy, (ar, en)) in CITIES[city_id]["zones"].items():
        lk[ar] = zid
        lk[en.lower()] = zid
        lk[zid.lower()] = zid
    return lk
COL_ALIASES = {"order_id": ["order_id", "order", "id"], "zone": ["zone", "area"], "lat": ["lat", "latitude"],
               "lon": ["lon", "lng", "long", "longitude"], "ready": ["ready_min", "ready"]}
MAX_UPLOAD_ROWS = 1000
READY_DEFAULT = 12
SAMPLE_CSV = pd.DataFrame({
    "order_id": [f"ORD-{201 + i}" for i in range(10)],
    "zone": ["Abdoun", "Abdoun", "Khalda", "Dabouq", "Sweifieh", "Sweifieh", "Jubeiha", "Shmeisani", "Khalda", "Abdoun"],
    "ready_min": [8, 9, 10, 11, 11, 12, 14, 15, 16, 18],
    "lat": [31.954, 31.956, 31.992, 31.991, 31.953, 31.955, 32.015, 31.965, 31.990, 31.952],
    "lon": [35.882, 35.885, 35.840, 35.825, 35.865, 35.868, 35.896, 35.906, 35.842, 35.880],
}).to_csv(index=False).encode("utf-8-sig")


def read_table(f):
    raw, name = f.getvalue(), f.name.lower()
    if name.endswith(".csv"):
        for enc in ("utf-8-sig", "cp1256", "latin-1"):
            try:
                return pd.read_csv(io.BytesIO(raw), encoding=enc), None
            except UnicodeDecodeError:
                continue
            except Exception:
                return None, "up_err_read"
        return None, "up_err_read"
    try:
        return pd.read_excel(io.BytesIO(raw)), None
    except ImportError:
        return None, "up_err_xlsx"
    except Exception:
        return None, "up_err_read"


def parse_orders(f, kit, city_id):
    df, err = read_table(f)
    if err:
        return None, [], err
    df.columns = [str(c).strip().lower() for c in df.columns]
    if df.empty:
        return None, [], "up_err_empty"

    def col(name):
        return next((a for a in COL_ALIASES[name] if a in df.columns), None)

    c_id, c_zone, c_lat, c_lon, c_rdy = (col(k) for k in ("order_id", "zone", "lat", "lon", "ready"))
    has_xy = bool(c_lat and c_lon)
    if not (c_zone or has_xy):
        return None, [], "up_err_cols"

    notes = []
    if len(df) > MAX_UPLOAD_ROWS:
        notes.append(("warning", "up_truncated", dict(total=len(df), max=MAX_UPLOAD_ROWS)))
        df = df.head(MAX_UPLOAD_ROWS)
    df = df.reset_index(drop=True)

    lookup = zone_lookup(city_id)
    rng = random.Random(42)
    ids, zones, pts, ready = [], [], [], []
    dropped = zone_only = ready_bad = 0
    for i in range(len(df)):
        r = df.iloc[i]
        zone_txt = str(r[c_zone]).strip() if c_zone and pd.notna(r[c_zone]) else ""
        lat = lon = float("nan")
        if has_xy:
            lat, lon = pd.to_numeric(r[c_lat], errors="coerce"), pd.to_numeric(r[c_lon], errors="coerce")
        if pd.notna(lat) and pd.notna(lon) and -90 <= lat <= 90 and -180 <= lon <= 180:
            pt = (float(lat), float(lon))
            label = lookup.get(zone_txt.lower(), lookup.get(zone_txt, zone_txt or "—"))
        elif zone_txt.lower() in lookup or zone_txt in lookup:
            label = lookup.get(zone_txt.lower(), lookup.get(zone_txt))
            lat0, lon0 = ZONES[label]
            pt = (lat0 + rng.uniform(-0.004, 0.004), lon0 + rng.uniform(-0.004, 0.004))
            zone_only += 1
        else:
            dropped += 1
            continue
        rv = pd.to_numeric(r[c_rdy], errors="coerce") if c_rdy else float("nan")
        if pd.notna(rv) and 0 <= rv <= 600:
            ready.append(int(round(rv)))
        else:
            ready.append(READY_DEFAULT)
            ready_bad += 1
        ids.append(str(r[c_id]).strip() if c_id and pd.notna(r[c_id]) else f"ORD-{101 + len(ids)}")
        zones.append(label)
        pts.append(pt)

    if not pts:
        return None, notes, "up_err_norows"
    if dropped:
        notes.append(("warning", "up_dropped", dict(n=dropped)))
    if zone_only:
        notes.append(("info", "up_zone_only", dict(n=zone_only)))
    if ready_bad:
        notes.append(("info", "up_ready_def", dict(n=ready_bad, d=READY_DEFAULT)))
    if max(road_km(kit, p) for p in pts) > 100:
        notes.append(("warning", "up_far", {}))
    return dict(order_ids=ids, zone=zones, pts=pts, ready=ready), notes, None


def upload_panel():
    c_up, c_dl = st.columns([3, 1])
    with c_up:
        st.caption(t("up_help"))
        f = st.file_uploader(t("up_lbl"), type=["csv", "xlsx"], key="orders_file")
    with c_dl:
        st.download_button(t("dl_tpl"), SAMPLE_CSV, "vektor_sample_orders.csv", "text/csv")
    kit = kit_coords
    if f is None:
        return None
    parsed, notes, err = parse_orders(f, kit, city)
    if err:
        st.error(t(err))
        return None
    st.success(t("up_ok", n=len(parsed["pts"])))
    for level, key, kw in notes:
        (st.warning if level == "warning" else st.info)(t(key, **kw))
    return run_engine(parsed["order_ids"], parsed["zone"], parsed["pts"], parsed["ready"], kit,
                      max_batch, batch_window, merge_radius, speed, service_min, drivers)


def show_results(res, upload):
    n_o = len(res["pts"])
    kit, pts, ready, eta_v = res["kit"], res["pts"], res["ready"], res["eta_v"]
    routes, trip_rows, vek_km, trad_d = res["routes"], res["trip_rows"], res["vek_km"], res["trad_d"]
    trad_km = 2 * sum(trad_d)
    km_save = 1 - vek_km / max(trad_km, 1e-9)
    ids = res["order_ids"]
    zlab = [zn(z) if z in ZONE_NAMES else z for z in res["zone"]]

    c_order, c_zone, c_ready = t("c_order"), t("c_zone"), t("c_ready")
    c_dec, c_et, c_ev, c_sla = t("c_decision"), t("c_eta_trad"), t("c_eta_vek"), t("c_sla")
    orders = pd.DataFrame({
        c_order: ids, c_zone: zlab, c_ready: ready,
        c_dec: [t("decision_v", t=res["trip_of"][i], s=res["stop_of"][i]) for i in range(n_o)],
        c_et: [round(x, 1) for x in res["trad_eta"]],
        c_ev: [eta_v[i] for i in range(n_o)],
        c_sla: ["✅" if ready[i] + eta_v[i] <= sla else "❌" for i in range(n_o)],
        "_t": [res["trip_of"][i] for i in range(n_o)],
        "_s": [res["stop_of"][i] for i in range(n_o)],
    })
    table = orders.sort_values(["_t", "_s"]).drop(columns=["_t", "_s"])
    avg_trad, avg_vek = orders[c_et].mean(), orders[c_ev].mean()

    g1, g2, g3, g4 = st.columns(4)
    g1.metric(t("g_trad"), t("km_v", x=trad_km))
    g2.metric(t("g_vek"), t("km_v", x=vek_km), f"-{km_save:.0%}", delta_color="inverse")
    g3.metric(t("g_trips"), t("g_trips_v", a=len(routes), b=n_o))
    g4.metric(t("g_eta"), t("min_v", x=avg_vek), t("min_d", x=avg_vek - avg_trad), delta_color="inverse")

    if upload:
        s_t = sum(ready[i] + res["trad_eta"][i] <= sla for i in range(n_o)) / n_o
        s_v = sum(ready[i] + eta_v[i] <= sla for i in range(n_o)) / n_o
        km_one, km_label = km_save, t("q_km_one")
        pitch = t("pitch_client", n=n_o, d=drivers, km=km_save, v=s_v, sla=sla, t=s_t, w=batch_window)
        if n_o < 30:
            st.caption(t("up_few", n=n_o, p=100 / n_o))
    else:
        s_t, s_v, km_one, km_label = mc["sla_trad"], mc["sla_vek"], mc["km_save"], t("q_km")
        pitch = t("pitch", n=n_o, d=drivers, km=km_one, v=s_v, sla=sla, t=s_t, w=batch_window)
        st.caption(t("round_note", runs=MC_RUNS))

    q1, q2, q3 = st.columns(3)
    q1.metric(t("q_trad", sla=sla), f"{s_t:.0%}")
    q2.metric(t("q_vek", sla=sla), f"{s_v:.0%}", t("pts_d", x=(s_v - s_t) * 100))
    q3.metric(km_label, f"{km_one:.0%}")
    st.info(pitch)
    st.caption(t("compare_note", e=eff_gain))
    if len(routes) > drivers:
        st.caption(t("queue_note", r=len(routes), d=drivers, n=n_o))

    palette = px.colors.qualitative.Bold
    fig_map = go.Figure()
    for k, path in routes:
        col = palette[(k - 1) % len(palette)]
        coords = [kit] + [pts[j] for j in path] + [kit]
        labels = [t("kitchen_name")] + [t("hover", o=ids[j], z=zlab[j], e=eta_v[j]) for j in path] + [t("back_kitchen")]
        fig_map.add_trace(go.Scattermap(
            lat=[c[0] for c in coords], lon=[c[1] for c in coords], mode="lines+markers",
            line=dict(width=3, color=col), marker=dict(size=9, color=col),
            hovertext=labels, hoverinfo="text", name=t("trip_name", n=k)))
    fig_map.add_trace(go.Scattermap(
        lat=[kit[0]], lon=[kit[1]], mode="markers+text", marker=dict(size=18, color="#0F172A"),
        text=[t("kitchen_label")], textposition="top right", hoverinfo="skip", name=t("kitchen_name")))
    all_lat = [p[0] for p in pts] + [kit[0]]
    all_lon = [p[1] for p in pts] + [kit[1]]
    fig_map.update_layout(
        map=dict(style="open-street-map", zoom=10.5,
                 center=dict(lat=sum(all_lat) / len(all_lat), lon=sum(all_lon) / len(all_lon))),
        margin=dict(l=0, r=0, t=0, b=0), height=460, legend=dict(orientation="h"))
    st.plotly_chart(fig_map, width="stretch")
    st.caption(t("map_note"))
    st.caption(t("zones_note"))

    with st.expander(t("orders_exp"), expanded=False):
        st.dataframe(table, width="stretch", hide_index=True)
    with st.expander(t("trips_exp"), expanded=False):
        st.dataframe(pd.DataFrame(
            [{t("t_trip"): f"#{r[0]}", t("t_orders"): r[1], t("t_dist"): r[2], t("t_wait"): r[3], t("t_dur"): r[4]}
             for r in trip_rows]), width="stretch", hide_index=True)
    st.download_button(t("download"), table.to_csv(index=False).encode("utf-8-sig"), "vektor_dispatch.csv", "text/csv")


# ---------- Header ----------
st.markdown('<p class="main-header">⚡ Vektor Decision Intelligence Simulator</p>', unsafe_allow_html=True)
st.markdown(f'<p class="sub-header">{t("subtitle")}</p>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["🚚 Vektor Logistics", "🏥 Vektor Health", "🚌 Vektor Mobility"])

# =====================================================
# Tab 1: Logistics
# =====================================================
with tab1:
    st.subheader(t("log_sub"))

    with st.container(border=True):
        st.markdown(t("inp_card_h"))
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            daily_orders = st.number_input(t("daily_orders"), 50, 10000, 450, 50, key="daily_orders")
        with c2:
            num_drivers = st.number_input(t("num_drivers"), 5, 500, 25, 5, key="num_drivers")
        with c3:
            cost_per_order = st.number_input(t("cost_per_order", c=curr), 0.5, 50.0, 1.5, 0.25, key="cost_per_order")
        with c4:
            late_rate = st.slider(t("late_rate"), 5, 45, 18, key="late_rate")

    new_cost = cost_per_order * (1 - eff_gain)
    monthly_savings = daily_orders * (cost_per_order - new_cost) * 30
    mc = mc_summary(n_sim, city, kit_coords, max_batch, batch_window, merge_radius, speed, service_min, sla, drivers)
    new_late = max(0.0, round(late_rate + (mc["sla_trad"] - mc["sla_vek"]) * 100, 1))
    saved_drivers = int(num_drivers * driver_save)
    net_m, roi, payback = roi_block(monthly_savings, fee_log, setup_log)

    with st.container(border=True):
        st.markdown(t("fin_h"))
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(t("m_gross"), f"{monthly_savings:,.0f} {curr}", t("m_gross_d", p=int(eff_gain * 100)))
        m2.metric(t("m_net"), f"{net_m:,.0f} {curr}", t("m_net_d", fee=f"{fee_log:,.0f}"))
        m3.metric(t("roi"), f"{roi:,.0f}%")
        m4.metric(t("payback"), t("payback_v", x=payback) if payback else t("payback_none"))

        m5, m6 = st.columns(2)
        m5.metric(t("late_exp"), f"{new_late}%", f"{new_late - late_rate:+.1f}%", delta_color="inverse")
        m6.metric(t("fleet_saved"), t("fleet_saved_v", n=saved_drivers), t("fleet_saved_d"))

        comp = pd.DataFrame({
            t("sys"): [t("sys_trad"), "Vektor"],
            t("monthly_cost"): [daily_orders * cost_per_order * 30, daily_orders * new_cost * 30 + fee_log],
        })
        fig = px.bar(comp, x=t("sys"), y=t("monthly_cost"), color=t("sys"),
                     title=t("cost_title", c=curr), color_discrete_sequence=[COLOR_TRAD, COLOR_PRIMARY])
        fig.update_layout(height=320, showlegend=False)
        st.plotly_chart(fig, width="stretch")

    with st.container(border=True):
        st.markdown(t("sim_h"))
        mode = st.radio(t("data_mode"), ["sim", "upload"], horizontal=True, key="data_mode",
                        format_func=lambda m: t("mode_sim") if m == "sim" else t("mode_up"))
        if mode == "sim":
            if st.button(t("sim_btn")):
                st.session_state.seed = random.randint(1, 10_000)
                st.toast(t("sim_toast"), icon="⚡")
            show_results(core_sim(st.session_state.seed, n_sim, city, kit_coords, max_batch, batch_window, merge_radius,
                                  speed, service_min, drivers), upload=False)
        else:
            up_res = upload_panel()
            if up_res is None:
                st.info(t("up_prompt"))
            else:
                show_results(up_res, upload=True)

# =====================================================
# Tab 2: Health
# =====================================================
with tab2:
    st.subheader(t("med_sub"))

    with st.container(border=True):
        st.markdown(t("inp_card_h"))
        h1, h2, h3, h4 = st.columns(4)
        with h1:
            num_rooms = st.number_input(t("num_rooms"), 1, 50, 6, 1, key="num_rooms")
        with h2:
            op_hours = st.number_input(t("op_hours"), 4, 24, 10, 1, key="op_hours")
        with h3:
            no_show = st.slider(t("no_show"), 5, 35, 16, key="no_show")
        with h4:
            margin_hr = st.number_input(t("margin_hr", c=curr), 20, 2000, 120, 10, key="margin_hr")

    cur_util = max(0, 100 - no_show - turnover_gap)
    opt_util = min(util_cap, cur_util + util_uplift)
    opt_util = max(opt_util, cur_util)
    hours_month = num_rooms * op_hours * 26
    cur_rev = hours_month * cur_util / 100 * margin_hr
    opt_rev = hours_month * opt_util / 100 * margin_hr
    extra_m = opt_rev - cur_rev
    net_hm, roi_h, payback_h = roi_block(extra_m, fee_med, setup_med)

    with st.container(border=True):
        st.markdown(t("med_h"))
        a1, a2, a3, a4 = st.columns(4)
        a1.metric(t("util_cur"), f"{cur_util}%", t("util_cur_d"), delta_color="off")
        a2.metric(t("util_opt"), f"{opt_util}%", t("util_opt_d", d=opt_util - cur_util))
        a3.metric(t("extra_m"), f"{extra_m:,.0f} {curr}")
        a4.metric(t("extra_y"), f"{extra_m * 12:,.0f} {curr}")

        b1, b2, b3 = st.columns(3)
        b1.metric(t("net_after"), f"{net_hm:,.0f} {curr}")
        b2.metric(t("roi"), f"{roi_h:,.0f}%")
        b3.metric(t("payback"), t("payback_v", x=payback_h) if payback_h else t("payback_none"))

    with st.container(border=True):
        st.markdown(t("gantt_h"))
        start = datetime.combine(date.today(), time(8, 0))
        H = float(op_hours)
        cur_busy = H * cur_util / 100
        opt_extra = H * (opt_util - cur_util) / 100
        waste = max(0.0, H - cur_busy)
        S_SCHED, S_WASTE, S_STER, S_ADD = t("st_sched"), t("st_waste"), t("st_sterile"), t("st_added")

        def seg(task, offset, hours, status):
            s = start + timedelta(hours=offset)
            return dict(Task=task, Start=s, Finish=s + timedelta(hours=max(hours, 0.01)), Status=status)

        rows, tm = [], 0.0
        for hrs, status in [(cur_busy * 0.5, S_SCHED), (waste, S_WASTE), (cur_busy * 0.5, S_SCHED)]:
            rows.append(seg(t("task_trad"), tm, hrs, status))
            tm += hrs

        remaining = max(0.0, H - cur_busy - opt_extra)
        tm = 0.0
        for hrs, status in [(cur_busy * 0.5, S_SCHED), (remaining / 2, S_STER), (opt_extra, S_ADD),
                            (remaining / 2, S_STER), (cur_busy * 0.5, S_SCHED)]:
            rows.append(seg(t("task_vek"), tm, hrs, status))
            tm += hrs

        fig_g = px.timeline(
            pd.DataFrame(rows), x_start="Start", x_end="Finish", y="Task", color="Status",
            title=t("gantt_title", h=op_hours),
            color_discrete_map={S_SCHED: COLOR_PRIMARY, S_WASTE: COLOR_WASTE, S_STER: "#CBD5E1", S_ADD: COLOR_ACCENT},
        )
        fig_g.update_yaxes(autorange="reversed")
        fig_g.update_layout(height=300)
        st.plotly_chart(fig_g, width="stretch")

# =====================================================
# Tab 3: Mobility (School Buses - Pilot)
# =====================================================
with tab3:
    st.subheader(t("mob_sub"))
    st.info(t("mob_pilot"))

    with st.container(border=True):
        st.markdown(t("inp_card_h"))
        mb1, mb2, mb3, mb4 = st.columns(4)
        with mb1:
            num_buses = st.number_input(t("num_buses"), 5, 200, 25, 1, key="num_buses")
        with mb2:
            bus_cost_yr = st.number_input(t("bus_cost_yr", c=curr), 1000, 60000, 13600, 500, key="bus_cost_yr")
        with mb3:
            bus_red_pct = st.slider(t("bus_red"), 5, 40, 20, key="bus_red")
        with mb4:
            max_ride = st.slider(t("max_ride"), 20, 75, 45, key="max_ride", help=t("max_ride_help"))

    buses_saved = int(num_buses) * int(bus_red_pct) // 100   # round down: never overstate savings; same rule as the landing page
    buses_after = int(num_buses) - buses_saved
    mob_save_y = buses_saved * bus_cost_yr
    mob_save_m = mob_save_y / 12
    net_bus, roi_bus, payback_bus = roi_block(mob_save_m, fee_bus, setup_bus)

    with st.container(border=True):
        st.markdown(t("mob_h"))
        mc1, mc2, mc3 = st.columns(3)
        mc1.metric(t("buses_saved"), t("buses_saved_v", n=buses_saved), t("buses_after", n=buses_after))
        mc2.metric(t("mob_save_y"), f"{mob_save_y:,.0f} {curr}")
        mc3.metric(t("mob_save_m"), f"{mob_save_m:,.0f} {curr}")

        nb1, nb2, nb3 = st.columns(3)
        nb1.metric(t("net_after"), f"{net_bus:,.0f} {curr}")
        nb2.metric(t("roi"), f"{roi_bus:,.0f}%")
        nb3.metric(t("payback"), t("payback_v", x=payback_bus) if payback_bus else t("payback_none"))

        mob_df = pd.DataFrame({
            t("sys"): [t("sys_trad"), "Vektor Mobility"],
            t("mob_chart_t", c=curr): [num_buses * bus_cost_yr, buses_after * bus_cost_yr + fee_bus * 12],
        })
        fig_m = px.bar(mob_df, x=t("sys"), y=t("mob_chart_t", c=curr), color=t("sys"),
                       title=t("mob_chart_t", c=curr), color_discrete_sequence=[COLOR_TRAD, COLOR_ACCENT])
        fig_m.update_layout(height=320, showlegend=False)
        st.plotly_chart(fig_m, width="stretch")

# =====================================================
# Lead capture
# =====================================================
DEFAULT_LEAD_ENDPOINT = "https://script.google.com/macros/s/AKfycbxyKSHtXFbHz1LWj0pW3CrW8wYsMIaPBhRpHvcDK1TPvFyx8lOp9AylrUmRpwAnIAak/exec"
LEAD_FIELDS = ["الوقت", "الاسم", "الشركة", "القطاع", "التواصل", "ملاحظات", "ملخص المحاكاة", "اللغة"]
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def valid_contact(c: str) -> bool:
    c = c.strip()
    return bool(EMAIL_RE.fullmatch(c)) or len(re.sub(r"\D", "", c)) >= 9


def neutralize(v) -> str:
    v = str(v).strip()
    if v[:1] in ("=", "@") or (v[:1] in ("+", "-") and not v[1:].replace(" ", "").isdigit()):
        return "'" + v
    return v


def save_lead(lead: dict) -> list:
    row = [neutralize(lead[k]) for k in LEAD_FIELDS]
    done = []
    try:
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
    try:
        import urllib.request
        import urllib.parse
        endpoint = DEFAULT_LEAD_ENDPOINT
        try:  # st.secrets raises when no secrets file exists at all, which must not disable the default endpoint
            endpoint = st.secrets["leads"]["endpoint"]
        except Exception:
            pass
        payload = urllib.parse.urlencode({
            "name": lead["الاسم"],
            "company": lead["الشركة"],
            "sector": lead["القطاع"],
            "contact": lead["التواصل"],
            "notes": lead["ملاحظات"],
            "summary": lead["ملخص المحاكاة"],
            "lang": lead["اللغة"],
            "website": "",
        }).encode("utf-8")
        req = urllib.request.Request(endpoint, data=payload, method="POST")
        with urllib.request.urlopen(req, timeout=10) as resp:
            reply = json.loads(resp.read().decode("utf-8") or "{}")
            if resp.status == 200 and reply.get("ok") is True:   # the script answers 200 even when it rejects the lead
                done.append("sheet")
            else:
                print("[LEAD] sheet endpoint rejected the lead:", reply)
    except Exception as e:
        print("[LEAD] sheet failed:", e)
    try:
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
with st.container(border=True):
    st.markdown(t("lead_h"))
    st.caption(t("lead_sub"))

    if st.session_state.get("lead_sent"):
        st.success(t("lead_sent"))
    else:
        with st.form("lead_form"):
            f1, f2 = st.columns(2)
            name = f1.text_input(t("f_name"), max_chars=80, key="lead_name")
            company = f2.text_input(t("f_company"), max_chars=120, key="lead_company")
            sector = f1.selectbox(t("f_sector"), list(SECTORS), key="lead_sector", format_func=lambda s: SECTORS[s][LI])
            contact = f2.text_input(t("f_contact"), max_chars=120, key="lead_contact", placeholder=t("f_contact_ph"))
            notes = st.text_area(t("f_notes"), max_chars=500, key="lead_notes")
            consent = st.checkbox(t("f_consent"), key="lead_consent")
            submitted = st.form_submit_button(t("f_submit"))

        if submitted:
            if not (name.strip() and company.strip() and contact.strip()):
                st.error(t("err_missing"))
            elif not valid_contact(contact):
                st.error(t("err_contact"))
            elif not consent:
                st.error(t("err_consent"))
            else:
                lead = {
                    "الوقت": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "الاسم": name, "الشركة": company, "القطاع": SECTORS[sector][1],
                    "التواصل": contact, "ملاحظات": notes,
                    "ملخص المحاكاة": (f"Logistics: monthly savings {monthly_savings:,.0f} {curr}, ROI {roi:,.0f}% | "
                                      f"Healthcare: extra monthly margin {extra_m:,.0f} {curr}, ROI {roi_h:,.0f}% | "
                                      f"Mobility: est. annual savings {mob_save_y:,.0f} {curr}, ROI {roi_bus:,.0f}%"),
                    "اللغة": "ar" if IS_AR else "en",
                }
                channels = save_lead(lead)
                st.session_state.lead_sent = True
                if not {"sheet", "email"} & set(channels):
                    print("[LEAD] WARNING: no remote channel succeeded, lead only in:", channels)
                st.rerun()

st.caption(t("disclaimer"))
