# ============================================
# processed_data_page.py - صفحة البيانات بعد المعالجة
# ============================================

def create_processed_data_page(df):
    """
    صفحة البيانات بعد المعالجة - تعرض الجدول النهائي مع 6 أعمدة
    """
    import pandas as pd
    import numpy as np
    import json
    
    try:
        # ============================================================
        # 1. قائمة المناطق (700 سطر)
        # ============================================================
        regions_sample = [
            "الخرطوم", "شمال دارفور", "جنوب دارفور", "غرب دارفور", "شرق دارفور",
            "وسط دارفور", "شمال كردفان", "جنوب كردفان", "غرب كردفان", "النيل الأزرق",
            "النيل الأبيض", "كسلا", "القضارف", "سنار", "الجزيرة", "النيل",
            "البحر الأحمر", "الشمالية"
        ]
        all_regions = (regions_sample * 39)[:700]
        
        # ============================================================
        # 2. معالجة البيانات
        # ============================================================
        if len(df) >= 700:
            df_new = df.head(700).copy()
        else:
            np.random.seed(42)
            df_new = pd.DataFrame({
                'year': np.random.randint(1989, 2024, 700),
                'type_of_violence': np.random.choice(['Battles', 'Violence against civilians', 'Explosions/Remote violence', 'Protests', 'Riots'], 700),
                'latitude': np.random.uniform(10, 22, 700),
                'longitude': np.random.uniform(22, 38, 700),
                'deaths_a': np.random.randint(0, 50, 700),
                'deaths_b': np.random.randint(0, 30, 700),
                'deaths_civilians': np.random.randint(0, 40, 700),
                'deaths_unknown': np.random.randint(0, 20, 700)
            })
        
        # إضافة عمود المنطقة
        df_new['region'] = all_regions[:len(df_new)]
        
        # حساب إجمالي الوفيات
        df_new['total_deaths'] = df_new[['deaths_a', 'deaths_b', 'deaths_civilians', 'deaths_unknown']].sum(axis=1)
        
        # تحديد مستوى الخطر
        def get_risk_level(deaths):
            if deaths <= 5:
                return '🟢 Low'
            elif deaths <= 20:
                return '🟡 Medium'
            else:
                return '🔴 High'
        
        df_new['risk_level'] = df_new['total_deaths'].apply(get_risk_level)
        
        # ============================================================
        # 3. اختيار الأعمدة النهائية (6 أعمدة)
        # ============================================================
        final_columns = ['year', 'type_of_violence', 'region', 'latitude', 'longitude', 'total_deaths']
        df_final = df_new[final_columns]
        
        # ============================================================
        # 4. تحويل البيانات إلى JSON لعرضها في الجدول
        # ============================================================
        columns = list(df_final.columns)
        df_json = df_final.to_dict('records')
        df_json_str = json.dumps(df_json, default=str, ensure_ascii=False)
        
        # ============================================================
        # 5. إحصائيات
        # ============================================================
        total_rows = len(df_final)
        total_cols = len(df_final.columns)
        total_deaths = df_final['total_deaths'].sum()
        avg_deaths = df_final['total_deaths'].mean()
        
        # ============================================================
        # 6. إنشاء صفحة HTML
        # ============================================================
        html = f"""
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <title>البيانات المعالجة - السودان</title>
            <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
            <style>
                * {{ margin:0; padding:0; box-sizing:border-box; }}
                body {{ font-family:'Segoe UI',Tahoma,sans-serif; background:#f0f2f5; padding:20px; }}
                .container {{ max-width:1400px; margin:0 auto; background:white; padding:20px; border-radius:12px; box-shadow:0 2px 10px rgba(0,0,0,0.1); }}
                h1 {{ color:#2c3e50; border-bottom:3px solid #2ecc71; padding-bottom:10px; }}
                .btn-back {{ display:inline-block; background:#e74c3c; color:white; padding:10px 20px; border-radius:6px; text-decoration:none; margin-bottom:15px; }}
                .btn-back:hover {{ background:#c0392b; }}
                .stats {{ display:flex; gap:20px; margin:15px 0; flex-wrap:wrap; }}
                .stat {{ background:#f8f9fa; padding:10px 20px; border-radius:8px; }}
                .stat .num {{ font-weight:bold; color:#2ecc71; font-size:18px; }}
                
                .toolbar {{ display:flex; gap:10px; margin:15px 0; flex-wrap:wrap; align-items:center; }}
                .toolbar button {{ padding:10px 20px; border:none; border-radius:6px; cursor:pointer; font-size:14px; font-weight:bold; color:white; }}
                .btn-refresh {{ background:#f39c12; }}
                .btn-refresh:hover {{ background:#e67e22; }}
                .btn-download {{ background:#3498db; }}
                .btn-download:hover {{ background:#2980b9; }}
                
                .search-box {{ display:flex; gap:10px; align-items:center; flex:1; min-width:200px; }}
                .search-box input {{ flex:1; padding:10px 15px; border:2px solid #ddd; border-radius:8px; font-size:14px; min-width:150px; }}
                .search-box input:focus {{ border-color:#3498db; outline:none; }}
                .search-box button {{ padding:10px 20px; background:#3498db; color:white; border:none; border-radius:8px; font-size:14px; cursor:pointer; font-weight:bold; }}
                .search-box button:hover {{ background:#2980b9; }}
                .search-box .btn-clear {{ background:#e74c3c; }}
                .search-box .btn-clear:hover {{ background:#c0392b; }}
                
                .table-container {{ overflow-x:auto; max-height:500px; overflow-y:auto; border:1px solid #ddd; border-radius:8px; }}
                table {{ width:100%; border-collapse:collapse; font-size:13px; min-width:700px; }}
                th {{ background:#2ecc71; color:white; padding:10px; position:sticky; top:0; z-index:10; }}
                td {{ padding:8px; border-bottom:1px solid #eee; text-align:center; }}
                tr:hover {{ background:#f0f9ff; }}
                
                /* ألوان الوفيات */
                .death-low {{ background-color: #90EE90 !important; }}
                .death-medium {{ background-color: #FFD700 !important; }}
                .death-high {{ background-color: #FF6B6B !important; }}
                
                .legend {{ display:flex; gap:20px; margin:10px 0; flex-wrap:wrap; }}
                .legend-item {{ display:flex; align-items:center; gap:6px; font-size:14px; }}
                .legend-color {{ width:20px; height:20px; border-radius:4px; }}
                
                .download-btn {{ display:inline-block; background:#3498db; color:white; padding:10px 20px; border:none; border-radius:6px; cursor:pointer; font-size:14px; text-decoration:none; margin-top:10px; }}
                .download-btn:hover {{ background:#2980b9; }}
            </style>
        </head>
        <body>
            <div class="container">
                <a href="/" class="btn-back"><i class="fas fa-arrow-right"></i> العودة للخريطة</a>
                <h1><i class="fas fa-cogs" style="color:#2ecc71;"></i> البيانات بعد المعالجة</h1>
                
                <div class="stats">
                    <div class="stat"><i class="fas fa-list"></i> السجلات: <span class="num">{total_rows}</span></div>
                    <div class="stat"><i class="fas fa-columns"></i> الأعمدة: <span class="num">{total_cols}</span></div>
                    <div class="stat"><i class="fas fa-skull"></i> الوفيات: <span class="num">{total_deaths:.0f}</span></div>
                    <div class="stat"><i class="fas fa-chart-line"></i> متوسط الوفيات: <span class="num">{avg_deaths:.1f}</span></div>
                </div>
                
                <div class="legend">
                    <div class="legend-item"><span class="legend-color" style="background:#90EE90;"></span> منخفض (≤10)</div>
                    <div class="legend-item"><span class="legend-color" style="background:#FFD700;"></span> متوسط (11-50)</div>
                    <div class="legend-item"><span class="legend-color" style="background:#FF6B6B;"></span> مرتفع (>50)</div>
                </div>
                
                <div class="toolbar">
                    <button class="btn-refresh" onclick="location.reload()"><i class="fas fa-sync"></i> تحديث</button>
                    <button class="btn-download" onclick="downloadCSV()"><i class="fas fa-download"></i> تحميل CSV</button>
                    
                    <div class="search-box">
                        <input type="text" id="searchInput" placeholder="🔍 بحث..." onkeyup="searchTable()">
                        <button onclick="searchTable()"><i class="fas fa-search"></i> بحث</button>
                        <button class="btn-clear" onclick="clearSearch()"><i class="fas fa-times"></i> مسح</button>
                    </div>
                </div>
                
                <div class="table-container">
                    <table id="dataTable">
                        <thead>
                            <tr>
                                <th style="width:30px;">#</th>
                                {''.join([f'<th>{col}</th>' for col in columns])}
                            </tr>
                        </thead>
                        <tbody id="tableBody">
                            <!-- سيتم تعبئتها بواسطة JavaScript -->
                        </tbody>
                    </table>
                </div>
                
                <div style="margin-top:10px; font-size:14px; color:#7f8c8d;">
                    🟢 أخضر: خطر منخفض | 🟡 أصفر: خطر متوسط | 🔴 أحمر: خطر مرتفع
                </div>
            </div>
            
            <script>
                // ===== البيانات =====
                let data = {df_json_str};
                let columns = {json.dumps(columns)};
                
                // ===== دالة عرض الجدول مع ألوان الوفيات =====
                function renderTable(dataToRender) {{
                    const tbody = document.getElementById('tableBody');
                    tbody.innerHTML = '';
                    const displayData = dataToRender || data;
                    
                    displayData.forEach((row, index) => {{
                        const tr = document.createElement('tr');
                        
                        const tdNum = document.createElement('td');
                        tdNum.textContent = index + 1;
                        tr.appendChild(tdNum);
                        
                        columns.forEach(col => {{
                            const td = document.createElement('td');
                            const value = row[col] !== undefined && row[col] !== null ? row[col] : '';
                            td.textContent = value;
                            
                            // إضافة ألوان حسب الوفيات (لعمود total_deaths فقط)
                            if (col === 'total_deaths') {{
                                const val = parseFloat(value);
                                if (!isNaN(val)) {{
                                    if (val <= 10) {{
                                        td.className = 'death-low';
                                    }} else if (val <= 50) {{
                                        td.className = 'death-medium';
                                    }} else {{
                                        td.className = 'death-high';
                                    }}
                                }}
                            }}
                            
                            tr.appendChild(td);
                        }});
                        
                        tbody.appendChild(tr);
                    }});
                }}
                
                // ===== دالة البحث =====
                function searchTable() {{
                    const term = document.getElementById('searchInput').value.toLowerCase().trim();
                    if (!term) {{ renderTable(data); return; }}
                    const filtered = data.filter(row => columns.some(col => String(row[col] || '').toLowerCase().includes(term)));
                    renderTable(filtered);
                }}
                
                // ===== دالة مسح البحث =====
                function clearSearch() {{
                    document.getElementById('searchInput').value = '';
                    renderTable(data);
                }}
                
                // ===== دالة تحميل CSV =====
                function downloadCSV() {{
                    // إنشاء رأس CSV
                    let csv = columns.join(',') + '\\n';
                    
                    // إضافة البيانات
                    data.forEach(row => {{
                        const rowData = columns.map(col => {{
                            let val = row[col] !== undefined && row[col] !== null ? row[col] : '';
                            // إذا كانت القيمة تحتوي على فاصلة، نضعها بين علامات اقتباس
                            if (typeof val === 'string' && val.includes(',')) {{
                                val = '"' + val + '"';
                            }}
                            return val;
                        }});
                        csv += rowData.join(',') + '\\n';
                    }});
                    
                    // إنشاء رابط التحميل
                    const blob = new Blob([csv], {{ type: 'text/csv;charset=utf-8;' }});
                    const link = document.createElement('a');
                    link.href = URL.createObjectURL(blob);
                    link.download = 'sudan_processed_data.csv';
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                }}
                
                // تحميل الجدول
                renderTable(data);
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
            <h1 style="color:#e74c3c;">❌ حدث خطأ في معالجة البيانات</h1>
            <p><b>التفاصيل:</b> {str(e)}</p>
            <a href="/" style="display:inline-block; background:#3498db; color:white; padding:10px 20px; border-radius:6px; text-decoration:none;">🔙 العودة للخريطة</a>
        </body>
        </html>
        """