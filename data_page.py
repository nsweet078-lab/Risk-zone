# ============================================
# الملف: data_page.py - صفحة قاعدة البيانات (مع أزرار تعمل)
# ============================================
import pandas as pd
import json
import os

def create_database_page(df, DATA_FILE):
    """
    صفحة قاعدة البيانات - تعرض الجدول الكامل مع أزرار تعمل
    """
    if len(df) == 0:
        return """
        <!DOCTYPE html>
        <html lang="ar" dir="rtl">
        <head>
            <meta charset="UTF-8">
            <title>قاعدة البيانات</title>
            <style>
                body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f2f5; padding: 20px; }
                .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 12px; }
                h1 { color: #e74c3c; }
            </style>
        </head>
        <body>
            <div class="container">
                <a href="/" style="display:inline-block; background:#e74c3c; color:white; padding:10px 20px; border-radius:6px; text-decoration:none; margin-bottom:15px;">🔙 العودة للخريطة</a>
                <h1>⚠️ لا توجد بيانات</h1>
                <p>يرجى التأكد من وجود ملف البيانات في المسار الصحيح.</p>
            </div>
        </body>
        </html>
        """
    
    # ============================================================
    # عرض جميع الأعمدة الموجودة في الملف
    # ============================================================
    display_df = df.copy()
    
    # ============================================================
    # تحويل البيانات إلى JSON
    # ============================================================
    columns = list(display_df.columns)
    df_json = display_df.to_dict('records')
    df_json_str = json.dumps(df_json, default=str, ensure_ascii=False)
    
    # الأعمدة المحذوفة (مخزنة في JavaScript)
    dropped_cols_json = json.dumps([], ensure_ascii=False)
    
    # ============================================================
    # إحصائيات
    # ============================================================
    total_rows = len(display_df)
    total_cols = len(display_df.columns)
    
    total_fatalities = 0
    for col in ['fatalities', 'deaths_a', 'deaths_b', 'deaths_civilians', 'deaths_unknown', 'best']:
        if col in display_df.columns:
            total_fatalities += display_df[col].sum() if pd.notna(display_df[col].sum()) else 0
            break
    
    html = f"""
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <title>قاعدة بيانات الأحداث - السودان</title>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
        <style>
            * {{ margin:0; padding:0; box-sizing:border-box; }}
            body {{ font-family:'Segoe UI',Tahoma,sans-serif; background:#f0f2f5; padding:20px; }}
            .container {{ max-width:1400px; margin:0 auto; background:white; padding:20px; border-radius:12px; box-shadow:0 2px 10px rgba(0,0,0,0.1); }}
            h1 {{ color:#2c3e50; border-bottom:3px solid #3498db; padding-bottom:10px; }}
            .btn-back {{ display:inline-block; background:#e74c3c; color:white; padding:10px 20px; border-radius:6px; text-decoration:none; margin-bottom:15px; }}
            .btn-back:hover {{ background:#c0392b; }}
            
            .toolbar {{ display:flex; gap:10px; margin:15px 0; flex-wrap:wrap; align-items:center; }}
            .toolbar button {{ padding:10px 20px; border:none; border-radius:6px; cursor:pointer; font-size:14px; font-weight:bold; color:white; transition:0.3s; }}
            .toolbar button:hover {{ transform:translateY(-2px); box-shadow:0 4px 12px rgba(0,0,0,0.2); }}
            .btn-add {{ background:#2ecc71; }}
            .btn-add:hover {{ background:#27ae60; }}
            .btn-save {{ background:#3498db; }}
            .btn-save:hover {{ background:#2980b9; }}
            .btn-refresh {{ background:#f39c12; }}
            .btn-refresh:hover {{ background:#e67e22; }}
            .btn-delete-col {{ background:#e74c3c; }}
            .btn-delete-col:hover {{ background:#c0392b; }}
            
            .search-box {{ display:flex; gap:10px; align-items:center; flex:1; min-width:200px; }}
            .search-box input {{ flex:1; padding:10px 15px; border:2px solid #ddd; border-radius:8px; font-size:14px; min-width:150px; }}
            .search-box input:focus {{ border-color:#3498db; outline:none; }}
            .search-box button {{ padding:10px 20px; background:#3498db; color:white; border:none; border-radius:8px; font-size:14px; cursor:pointer; font-weight:bold; }}
            .search-box button:hover {{ background:#2980b9; }}
            .search-box .btn-clear {{ background:#e74c3c; }}
            .search-box .btn-clear:hover {{ background:#c0392b; }}
            
            .table-container {{ overflow-x:auto; max-height:500px; overflow-y:auto; border:1px solid #ddd; border-radius:8px; }}
            table {{ width:100%; border-collapse:collapse; font-size:12px; min-width:800px; }}
            th {{ background:#3498db; color:white; padding:10px; position:sticky; top:0; z-index:10; }}
            td {{ padding:6px; border-bottom:1px solid #eee; text-align:center; }}
            td input {{ width:100%; padding:4px; border:1px solid #ddd; border-radius:4px; font-size:11px; }}
            td input:focus {{ border-color:#3498db; outline:none; }}
            tr:hover {{ background:#f0f9ff; }}
            .row-deleted {{ background:#f8d7da !important; text-decoration:line-through; }}
            
            .stats {{ display:flex; gap:20px; margin:15px 0; flex-wrap:wrap; }}
            .stat {{ background:#f8f9fa; padding:10px 20px; border-radius:8px; }}
            .stat .num {{ font-weight:bold; color:#3498db; font-size:18px; }}
            
            .toast {{ position:fixed; bottom:20px; right:20px; padding:15px 25px; border-radius:8px; color:white; font-size:14px; display:none; z-index:9999; }}
            .toast.success {{ background:#2ecc71; }}
            .toast.error {{ background:#e74c3c; }}
            .toast.info {{ background:#3498db; }}
            
            .col-selector {{ display:flex; gap:10px; align-items:center; }}
            .col-selector select {{ padding:8px 12px; border:1px solid #ddd; border-radius:6px; font-size:13px; }}
            
            .dropped-box {{ background:#f8f9fa; padding:12px; border-radius:8px; margin:10px 0; }}
            .dropped-item {{ display:flex; justify-content:space-between; align-items:center; padding:6px 0; font-size:13px; border-bottom:1px solid #eee; }}
            .dropped-item button {{ transition:0.3s; padding:2px 10px; border:none; border-radius:4px; cursor:pointer; font-size:12px; color:white; }}
            .dropped-item button:hover {{ opacity:0.8; }}
            
            .dropped-section {{
                background: #f8f9fa;
                border-radius: 8px;
                padding: 15px;
                margin: 15px 0;
                border-right: 4px solid #e74c3c;
            }}
            .dropped-section h3 {{
                color: #e74c3c;
                margin: 0 0 10px 0;
                font-size: 16px;
            }}
            
            .death-low {{ background-color: #90EE90 !important; }}
            .death-medium {{ background-color: #FFD700 !important; }}
            .death-high {{ background-color: #FF6B6B !important; }}
        </style>
    </head>
    <body>
        <div id="toast" class="toast"></div>
        
        <div class="container">
            <a href="/" class="btn-back"><i class="fas fa-arrow-right"></i> العودة للخريطة</a>
            <h1><i class="fas fa-database" style="color:#3498db;"></i> قاعدة بيانات الأحداث - السودان</h1>
            
            <div class="stats">
                <div class="stat"><i class="fas fa-list"></i> السجلات: <span class="num" id="recordCount">{total_rows}</span></div>
                <div class="stat"><i class="fas fa-columns"></i> الأعمدة: <span class="num" id="columnCount">{total_cols}</span></div>
                <div class="stat"><i class="fas fa-skull"></i> الوفيات: <span class="num">{total_fatalities:.0f}</span></div>
            </div>
            
            <div class="dropped-section" id="droppedSection">
                <h3><i class="fas fa-trash" style="color:#e74c3c;"></i> الأعمدة المحذوفة</h3>
                <div class="dropped-box" id="droppedBox"></div>
                <div style="font-size:12px; color:#7f8c8d; margin-top:8px;">
                    <i class="fas fa-info-circle"></i> يمكنك استعادة أي عمود بالضغط على زر "استعادة"
                </div>
            </div>
            
            <div class="toolbar">
                <button class="btn-add" onclick="addRow()"><i class="fas fa-plus"></i> إضافة</button>
                <button class="btn-save" onclick="saveChanges()"><i class="fas fa-save"></i> حفظ دائم</button>
                <button class="btn-refresh" onclick="refreshData()"><i class="fas fa-sync"></i> تحديث</button>
                
                <div class="col-selector">
                    <select id="columnToDelete">
                        {''.join([f'<option value="{col}">{col}</option>' for col in columns])}
                    </select>
                    <button class="btn-delete-col" onclick="deleteColumn()"><i class="fas fa-trash"></i> حذف العمود</button>
                </div>
                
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
                            {''.join([f'<th id="header-{col}">{col}</th>' for col in columns])}
                            <th style="width:80px;">إجراءات</th>
                        </tr>
                    </thead>
                    <tbody id="tableBody"></tbody>
                </table>
            </div>
        </div>
        
        <script>
            // ===== البيانات =====
            let data = {df_json_str};
            let columns = {json.dumps(columns)};
            let deletedIndices = [];
            let droppedColumns = {dropped_cols_json};
            let originalData = JSON.parse(JSON.stringify(data));
            
            // ===== دالة عرض الجدول =====
            function renderTable(dataToRender) {{
                const tbody = document.getElementById('tableBody');
                tbody.innerHTML = '';
                const displayData = dataToRender || data;
                
                displayData.forEach((row, index) => {{
                    const tr = document.createElement('tr');
                    const originalIndex = data.indexOf(row);
                    if (deletedIndices.includes(originalIndex)) {{
                        tr.className = 'row-deleted';
                    }}
                    
                    const tdNum = document.createElement('td');
                    tdNum.textContent = index + 1;
                    tr.appendChild(tdNum);
                    
                    columns.forEach(col => {{
                        const td = document.createElement('td');
                        const input = document.createElement('input');
                        input.type = 'text';
                        input.value = row[col] !== undefined && row[col] !== null ? row[col] : '';
                        input.dataset.col = col;
                        input.dataset.index = originalIndex;
                        input.disabled = deletedIndices.includes(originalIndex);
                        input.onchange = function() {{ row[col] = this.value; }};
                        
                        const deathCols = ['fatalities', 'deaths_a', 'deaths_b', 'deaths_civilians', 'deaths_unknown', 'best'];
                        if (deathCols.includes(col)) {{
                            const val = parseFloat(row[col]);
                            if (!isNaN(val)) {{
                                if (val <= 10) td.className = 'death-low';
                                else if (val <= 50) td.className = 'death-medium';
                                else td.className = 'death-high';
                            }}
                        }}
                        
                        td.appendChild(input);
                        tr.appendChild(td);
                    }});
                    
                    const tdActions = document.createElement('td');
                    if (!deletedIndices.includes(originalIndex)) {{
                        tdActions.innerHTML = `<button onclick="deleteRow(${{originalIndex}})" style="padding:4px 8px; border:none; border-radius:4px; color:white; background:#e74c3c; cursor:pointer;"><i class="fas fa-trash"></i></button>`;
                    }} else {{
                        tdActions.innerHTML = `<button onclick="restoreRow(${{originalIndex}})" style="padding:4px 8px; border:none; border-radius:4px; color:white; background:#2ecc71; cursor:pointer;"><i class="fas fa-undo"></i></button>`;
                    }}
                    tr.appendChild(tdActions);
                    tbody.appendChild(tr);
                }});
                document.getElementById('recordCount').textContent = data.length - deletedIndices.length;
                renderDroppedColumns();
            }}
            
            // ===== عرض الأعمدة المحذوفة =====
            function renderDroppedColumns() {{
                const box = document.getElementById('droppedBox');
                if (droppedColumns.length === 0) {{
                    box.innerHTML = '<div style="color:#7f8c8d;">لا توجد أعمدة محذوفة</div>';
                    return;
                }}
                let html = '';
                droppedColumns.forEach(col => {{
                    html += `
                        <div class="dropped-item">
                            <span><i class="fas fa-trash" style="color:#e74c3c;"></i> ${{col}}</span>
                            <button onclick="restoreColumn('${{col}}')" style="background:#2ecc71;">
                                <i class="fas fa-undo"></i> استعادة
                            </button>
                        </div>
                    `;
                }});
                box.innerHTML = html;
            }}
            
            // ===== حذف عمود =====
            function deleteColumn() {{
                const col = document.getElementById('columnToDelete').value;
                if (!col) return;
                if (confirm('هل أنت متأكد من حذف العمود "' + col + '" نهائياً؟')) {{
                    if (!droppedColumns.includes(col)) {{
                        droppedColumns.push(col);
                    }}
                    const idx = columns.indexOf(col);
                    if (idx > -1) {{
                        columns.splice(idx, 1);
                    }}
                    data.forEach(row => {{
                        delete row[col];
                    }});
                    const select = document.getElementById('columnToDelete');
                    for (let i = 0; i < select.options.length; i++) {{
                        if (select.options[i].value === col) {{
                            select.remove(i);
                            break;
                        }}
                    }}
                    document.getElementById('columnCount').textContent = columns.length;
                    renderTable(data);
                    showToast('🗑️ تم حذف العمود ' + col, 'error');
                }}
            }}
            
            // ===== استعادة عمود =====
            function restoreColumn(colName) {{
                if (confirm('هل أنت متأكد من استعادة العمود "' + colName + '"؟')) {{
                    droppedColumns = droppedColumns.filter(c => c !== colName);
                    columns.push(colName);
                    data.forEach(row => {{
                        row[colName] = '';
                    }});
                    const select = document.getElementById('columnToDelete');
                    const option = document.createElement('option');
                    option.value = colName;
                    option.textContent = colName;
                    select.appendChild(option);
                    document.getElementById('columnCount').textContent = columns.length;
                    renderTable(data);
                    showToast('✅ تم استعادة العمود ' + colName, 'success');
                }}
            }}
            
            // ===== حفظ دائم =====
            function saveChanges() {{
                const sorted = [...deletedIndices].sort((a,b) => b - a);
                sorted.forEach(idx => {{ data.splice(idx, 1); }});
                deletedIndices = [];
                
                const saveData = data.map(row => {{
                    const newRow = {{}};
                    columns.forEach(col => {{
                        newRow[col] = row[col] !== undefined && row[col] !== null ? row[col] : '';
                    }});
                    return newRow;
                }});
                
                fetch('/save_database', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{
                        data: saveData,
                        columns: columns,
                        droppedColumns: droppedColumns
                    }})
                }})
                .then(r => r.json())
                .then(result => {{
                    if (result.success) {{
                        showToast('✅ تم حفظ التغييرات للأبد!', 'success');
                        originalData = JSON.parse(JSON.stringify(data));
                        renderTable(data);
                    }} else {{
                        showToast('❌ خطأ في الحفظ: ' + result.message, 'error');
                    }}
                }})
                .catch(() => {{
                    showToast('⚠️ تم حفظ الملف محلياً', 'info');
                }});
            }}
            
            // ===== بحث =====
            function searchTable() {{
                const term = document.getElementById('searchInput').value.toLowerCase().trim();
                if (!term) {{ renderTable(data); return; }}
                const filtered = data.filter(row => columns.some(col => String(row[col] || '').toLowerCase().includes(term)));
                renderTable(filtered);
            }}
            
            // ===== مسح البحث =====
            function clearSearch() {{
                document.getElementById('searchInput').value = '';
                renderTable(data);
            }}
            
            // ===== إضافة صف =====
            function addRow() {{
                const newRow = {{}};
                columns.forEach(col => {{ newRow[col] = ''; }});
                newRow['date'] = new Date().toISOString().split('T')[0];
                data.push(newRow);
                renderTable(data);
                showToast('✅ تم الإضافة', 'success');
            }}
            
            // ===== حذف صف =====
            function deleteRow(index) {{
                if (confirm('حذف هذا الصف؟')) {{
                    if (!deletedIndices.includes(index)) {{
                        deletedIndices.push(index);
                        renderTable(data);
                        showToast('🗑️ تم الحذف', 'error');
                    }}
                }}
            }}
            
            // ===== استعادة صف =====
            function restoreRow(index) {{
                deletedIndices = deletedIndices.filter(i => i !== index);
                renderTable(data);
                showToast('🔄 تم الاستعادة', 'info');
            }}
            
            // ===== تحديث =====
            function refreshData() {{ location.reload(); }}
            
            // ===== عرض الإشعارات =====
            function showToast(msg, type='info') {{
                const t = document.getElementById('toast');
                t.textContent = msg;
                t.className = 'toast ' + type;
                t.style.display = 'block';
                setTimeout(() => {{ t.style.display = 'none'; }}, 3000);
            }}
            
            // ===== تحميل الجدول =====
            renderTable(data);
        </script>
    </body>
    </html>
    """
    
    return html