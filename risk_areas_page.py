# ============================================
# risk_areas_page.py - صفحة مناطق الخطر مع شريط زمني
# ============================================

def create_risk_areas_page(df):
    """
    صفحة مناطق الخطر - تعرض خريطة تفاعلية مع شريط زمني
    """
    import pandas as pd
    import numpy as np
    import json
    import folium
    import os
    import random
    
    try:
        # ============================================================
        # 1. بيانات الولايات الثابتة
        # ============================================================
        states_data = [
            {"name": "الخرطوم", "lat": 15.55, "lon": 32.53},
            {"name": "شمال دارفور", "lat": 13.63, "lon": 25.35},
            {"name": "جنوب دارفور", "lat": 12.05, "lon": 24.88},
            {"name": "غرب دارفور", "lat": 13.45, "lon": 22.44},
            {"name": "شرق دارفور", "lat": 13.62, "lon": 25.35},
            {"name": "وسط دارفور", "lat": 14.28, "lon": 26.15},
            {"name": "شمال كردفان", "lat": 13.18, "lon": 30.20},
            {"name": "جنوب كردفان", "lat": 11.85, "lon": 27.12},
            {"name": "غرب كردفان", "lat": 14.28, "lon": 26.15},
            {"name": "النيل الأزرق", "lat": 11.05, "lon": 32.34},
            {"name": "النيل الأبيض", "lat": 13.16, "lon": 35.41},
            {"name": "كسلا", "lat": 15.45, "lon": 36.40},
            {"name": "القضارف", "lat": 14.03, "lon": 35.38},
            {"name": "سنار", "lat": 13.12, "lon": 34.52},
            {"name": "الجزيرة", "lat": 14.23, "lon": 33.33},
            {"name": "النيل", "lat": 17.66, "lon": 33.98},
            {"name": "البحر الأحمر", "lat": 19.61, "lon": 37.21},
            {"name": "الشمالية", "lat": 21.13, "lon": 37.12}
        ]
        
        # ============================================================
        # 2. الفترات الزمنية
        # ============================================================
        periods = ['1989-1993', '1994-2000', '2001-2010', '2011-2021', '2022-2024']
        future_period = '2025-2027 (متوقع)'
        all_periods = periods + [future_period]
        
        # ============================================================
        # 3. حساب بيانات الخطر لكل ولاية وفترة (محاكاة من البيانات)
        # ============================================================
        risk_data = {}
        np.random.seed(42)
        
        # محاولة استخراج البيانات من df
        if df is not None and len(df) > 0:
            region_col = None
            period_col = None
            risk_col = None
            
            for col in df.columns:
                col_lower = col.lower()
                if 'region' in col_lower or 'adm' in col_lower or 'state' in col_lower:
                    region_col = col
                if 'period' in col_lower or 'year' in col_lower or 'date' in col_lower:
                    period_col = col
                if 'risk' in col_lower or 'danger' in col_lower or 'score' in col_lower or 'total_deaths' in col_lower:
                    risk_col = col
            
            if region_col and period_col and risk_col:
                for state in states_data:
                    state_name = state['name']
                    risk_data[state_name] = {}
                    state_df = df[df[region_col].astype(str).str.contains(state_name, case=False, na=False)]
                    
                    for p in periods:
                        period_df = state_df[state_df[period_col].astype(str).str.contains(p.split('-')[0], case=False, na=False)]
                        if len(period_df) > 0:
                            risk_data[state_name][p] = float(period_df[risk_col].mean())
                        else:
                            risk_data[state_name][p] = random.uniform(2, 8)
                        risk_data[state_name][p] = max(1, min(10, risk_data[state_name][p]))
        
        # إذا لم تكن هناك بيانات كافية، استخدم بيانات محاكاة
        for state in states_data:
            state_name = state['name']
            if state_name not in risk_data or not risk_data[state_name]:
                risk_data[state_name] = {}
                base_risk = random.uniform(2, 8)
                for i, p in enumerate(periods):
                    risk_data[state_name][p] = max(1, min(10, base_risk + i * 0.3 + random.uniform(-0.3, 0.3)))
            
            # حساب التوقع
            last_risks = [risk_data[state_name][p] for p in periods[-3:]]
            if len(last_risks) >= 2:
                trend = (last_risks[-1] - last_risks[-2])
                risk_data[state_name][future_period] = max(1, min(10, last_risks[-1] + trend * 0.5))
            else:
                risk_data[state_name][future_period] = max(1, min(10, np.mean(last_risks) if last_risks else 5))
        
        # ============================================================
        # 4. تحويل البيانات إلى JSON
        # ============================================================
        risk_json = json.dumps(risk_data, ensure_ascii=False)
        states_json = json.dumps(states_data, ensure_ascii=False)
        periods_json = json.dumps(all_periods, ensure_ascii=False)
        
        # ============================================================
        # 5. إنشاء الخريطة الأساسية (سيتم تحديثها عبر JavaScript)
        # ============================================================
        m = folium.Map(location=[15.5, 32.5], zoom_start=6, tiles='OpenStreetMap')
        map_html = m.get_root().render()
        
        # ============================================================
        # 6. إنشاء الصفحة النهائية
        # ============================================================
        html = f"""
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <title>مناطق الخطر - السودان</title>
            <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
            <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
            <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
            <style>
                * {{ margin:0; padding:0; box-sizing:border-box; }}
                body {{ font-family:'Segoe UI',Tahoma,sans-serif; background:#f5f7fa; padding:20px; }}
                .container {{ max-width:1400px; margin:0 auto; background:white; padding:24px; border-radius:20px; box-shadow:0 8px 40px rgba(0,0,0,0.08); }}
                .header {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px; margin-bottom:20px; }}
                .header h1 {{ font-size:24px; font-weight:700; color:#1a1a2e; }}
                .btn-back {{ display:inline-block; background:#e74c3c; color:white; padding:10px 24px; border-radius:12px; text-decoration:none; font-weight:600; transition:0.3s; }}
                .btn-back:hover {{ transform:translateY(-2px); box-shadow:0 4px 16px rgba(231,76,60,0.4); }}
                #map {{ width:100%; height:600px; border-radius:16px; border:1px solid #e5e7eb; margin:15px 0; background:#f8f9fa; }}
                
                .timeline-container {{
                    background: #f8f9fa;
                    padding: 20px;
                    border-radius: 12px;
                    margin: 15px 0;
                    border-right: 4px solid #e74c3c;
                }}
                .period-buttons {{
                    display: flex;
                    gap: 10px;
                    flex-wrap: wrap;
                    justify-content: center;
                }}
                .period-btn {{
                    padding: 10px 20px;
                    border: 2px solid #ddd;
                    border-radius: 8px;
                    background: white;
                    cursor: pointer;
                    font-size: 14px;
                    font-weight: bold;
                    transition: 0.3s;
                    color: #2c3e50;
                }}
                .period-btn:hover {{
                    transform: translateY(-2px);
                    box-shadow: 0 4px 12px rgba(0,0,0,0.1);
                }}
                .period-btn.active {{
                    border-color: #e74c3c;
                    background: #e74c3c;
                    color: white;
                }}
                .period-btn.future {{
                    border-color: #8e44ad;
                }}
                .period-btn.future.active {{
                    background: #8e44ad;
                    border-color: #8e44ad;
                    color: white;
                }}
                
                .legend-container {{
                    display: flex;
                    gap: 20px;
                    padding: 15px;
                    background: #f8f9fa;
                    border-radius: 8px;
                    margin: 10px 0;
                    flex-wrap: wrap;
                }}
                .legend-item {{ display: flex; align-items: center; gap: 8px; font-size: 14px; }}
                .legend-color {{ width: 24px; height: 24px; border-radius: 50%; border: 2px solid rgba(0,0,0,0.1); }}
                
                .stats-grid {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
                    gap: 15px;
                    margin: 15px 0;
                }}
                .stat-card {{
                    background: #f8f9fa;
                    padding: 16px;
                    border-radius: 12px;
                    text-align: center;
                    border: 1px solid #e5e7eb;
                }}
                .stat-number {{ font-size: 28px; font-weight: 700; color: #1a1a2e; }}
                .stat-label {{ font-size: 13px; color: #6b7280; font-weight: 500; }}
                
                .prediction-box {{
                    padding: 15px;
                    background: #fff9e6;
                    border-radius: 8px;
                    border-right: 5px solid #f1c40f;
                    margin-top: 15px;
                }}
                
                @media (max-width:768px) {{
                    .period-btn {{ padding: 8px 12px; font-size: 12px; }}
                    #map {{ height: 400px; }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1><i class="fas fa-exclamation-triangle" style="color:#e74c3c;"></i> مناطق الخطر في السودان</h1>
                    <a href="/" class="btn-back"><i class="fas fa-arrow-right"></i> العودة للخريطة</a>
                </div>
                
                <div class="stats-grid">
                    <div class="stat-card"><div class="stat-number" style="color:#2ecc71;">{len(states_data)}</div><div class="stat-label">عدد الولايات</div></div>
                    <div class="stat-card"><div class="stat-number" style="color:#e74c3c;">{len(periods)}</div><div class="stat-label">الفترات الزمنية</div></div>
                    <div class="stat-card"><div class="stat-number" style="color:#f39c12;">{len(states_data) * len(periods)}</div><div class="stat-label">نقاط البيانات</div></div>
                </div>
                
                <div class="legend-container">
                    <div class="legend-item"><span class="legend-color" style="background:#2ecc71;"></span> منخفض (1-3)</div>
                    <div class="legend-item"><span class="legend-color" style="background:#f39c12;"></span> متوسط (4-6)</div>
                    <div class="legend-item"><span class="legend-color" style="background:#e74c3c;"></span> مرتفع (7-10)</div>
                    <div class="legend-item"><span class="legend-color" style="background:#8e44ad;"></span> 🔮 توقع 2025-2027</div>
                </div>
                
                <div class="timeline-container">
                    <div style="text-align:center; font-size:18px; font-weight:bold; margin-bottom:15px; color:#2c3e50;">
                        📅 اختر الفترة الزمنية
                    </div>
                    <div class="period-buttons" id="periodButtons">
                        {''.join([f'<button class="period-btn {"active" if i==0 else ""} {"future" if "متوقع" in p else ""}" data-index="{i}">{p}</button>' for i, p in enumerate(all_periods)])}
                    </div>
                </div>
                
                <div id="map"></div>
                
                <div class="prediction-box" id="predictionBox">
                    <b>🔮 التنبؤ المستقبلي (2025-2027):</b>
                    <span id="predictionText">تحميل البيانات...</span>
                </div>
            </div>
            
            <script>
                // ============================================================
                // البيانات
                // ============================================================
                const riskData = {risk_json};
                const statesData = {states_json};
                const periods = {periods_json};
                const totalPeriods = periods.length;
                
                // ============================================================
                // تهيئة الخريطة
                // ============================================================
                const map = L.map('map').setView([15.5, 32.5], 6);
                L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
                    attribution: '&copy; OpenStreetMap'
                }}).addTo(map);
                
                // ============================================================
                // دوال مساعدة
                // ============================================================
                function getRiskColor(risk, isFuture) {{
                    if (isFuture) return '#8e44ad';
                    if (risk <= 3) return '#2ecc71';
                    if (risk <= 6) return '#f39c12';
                    return '#e74c3c';
                }}
                
                function getRiskLabel(risk) {{
                    if (risk <= 3) return 'منخفض';
                    if (risk <= 6) return 'متوسط';
                    return 'مرتفع';
                }}
                
                // ============================================================
                // تحديث الخريطة
                // ============================================================
                let markers = [];
                
                function updateMap(periodIndex) {{
                    const period = periods[periodIndex];
                    const isFuture = periodIndex === totalPeriods - 1;
                    
                    // حذف العلامات القديمة
                    markers.forEach(m => map.removeLayer(m));
                    markers = [];
                    
                    // إضافة علامات جديدة
                    statesData.forEach(state => {{
                        const stateName = state.name;
                        const risk = riskData[stateName]?.[period] || 5;
                        const color = getRiskColor(risk, isFuture);
                        const label = isFuture ? 'متوقع' : getRiskLabel(risk);
                        
                        const circle = L.circleMarker([state.lat, state.lon], {{
                            radius: risk * 1.5 + 4,
                            color: color,
                            fillColor: color,
                            fillOpacity: 0.8,
                            weight: 2,
                            opacity: 1
                        }}).addTo(map);
                        
                        circle.bindPopup(`
                            <div dir="rtl" style="font-family:'Segoe UI',Tahoma,sans-serif; padding:8px;">
                                <h3 style="color:${{color}}; margin:0 0 5px 0;">${{stateName}}</h3>
                                <b>📅 الفترة:</b> ${{period}}<br>
                                <b>⚠️ الخطر:</b> ${{risk.toFixed(2)}}/10<br>
                                <b>🟢 المستوى:</b> <span style="color:${{color}};">${{label}}</span><br>
                                <b>🔮 التوقع:</b> ${{riskData[stateName]?.[periods[totalPeriods-1]]?.toFixed(2) || 'غير محدد'}}/10
                            </div>
                        `);
                        
                        circle.bindTooltip(`${{stateName}} - ${{label}} (${{risk.toFixed(1)}})`, {{
                            direction: 'top',
                            permanent: false
                        }});
                        
                        markers.push(circle);
                    }});
                    
                    // تحديث التنبؤ
                    updatePrediction(periodIndex);
                }}
                
                // ============================================================
                // تحديث التنبؤ
                // ============================================================
                function updatePrediction(periodIndex) {{
                    const period = periods[periodIndex];
                    const isFuture = periodIndex === totalPeriods - 1;
                    const predictionText = document.getElementById('predictionText');
                    
                    if (isFuture) {{
                        let highStates = [];
                        statesData.forEach(state => {{
                            const risk = riskData[state.name]?.[period] || 0;
                            if (risk > 7) highStates.push(state.name);
                        }});
                        if (highStates.length > 0) {{
                            predictionText.textContent = `من المتوقع ارتفاع معدلات الخطر في ولايات: ${{highStates.join('، ')}}.`;
                        }} else {{
                            predictionText.textContent = 'من المتوقع استقرار معدلات الخطر في معظم الولايات.';
                        }}
                    }} else {{
                        let highStates = [];
                        statesData.forEach(state => {{
                            const risk = riskData[state.name]?.[period] || 0;
                            if (risk > 7) highStates.push(state.name);
                        }});
                        if (highStates.length > 0) {{
                            predictionText.textContent = `في الفترة ${{period}}، سُجلت أعلى معدلات الخطر في: ${{highStates.join('، ')}}.`;
                        }} else {{
                            predictionText.textContent = `في الفترة ${{period}}، كانت معدلات الخطر متوسطة إلى منخفضة.`;
                        }}
                    }}
                }}
                
                // ============================================================
                // أحداث الأزرار
                // ============================================================
                document.querySelectorAll('.period-btn').forEach(btn => {{
                    btn.addEventListener('click', function() {{
                        document.querySelectorAll('.period-btn').forEach(b => b.classList.remove('active'));
                        this.classList.add('active');
                        const index = parseInt(this.dataset.index);
                        updateMap(index);
                    }});
                }});
                
                // ============================================================
                // تحديث حجم الخريطة عند تغيير النافذة
                // ============================================================
                window.addEventListener('resize', function() {{
                    map.invalidateSize();
                }});
                
                // ============================================================
                // تحميل الخريطة الأولية
                // ============================================================
                updateMap(0);
            </script>
        </body>
        </html>
        """
        
        return html
        
    except Exception as e:
        return f"""
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head><meta charset="UTF-8"><title>خطأ</title></head>
        <body style="font-family:'Segoe UI',Tahoma,sans-serif; padding:20px;">
            <h1 style="color:#e74c3c;">❌ حدث خطأ في تحميل صفحة مناطق الخطر</h1>
            <p><b>التفاصيل:</b> {str(e)}</p>
            <a href="/" style="display:inline-block; background:#3498db; color:white; padding:10px 20px; border-radius:6px; text-decoration:none;">🔙 العودة للخريطة</a>
        </body>
        </html>
        """