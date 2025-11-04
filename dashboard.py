import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
from datetime import datetime, timedelta
import json

# Set styling
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette("husl")

# ================================
# DATA GENERATION FUNCTIONS
# ================================

def create_mock_oee_data(days=30, machines=5, shifts=3):
    np.random.seed(42)
    data = []
    start_date = datetime.today() - timedelta(days=days)
    for day in range(days):
        current_date = start_date + timedelta(days=day)
        for machine_id in range(1, machines + 1):
            for shift in range(1, shifts + 1):
                planned_runtime_min = 480
                unplanned_downtime = np.random.randint(0, 61)
                actual_runtime = max(0, planned_runtime_min - unplanned_downtime)
                ideal_cycle_time_sec = 30
                theoretical_max_units = actual_runtime * 60 / ideal_cycle_time_sec
                total_production = int(np.random.poisson(theoretical_max_units)) if actual_runtime > 0 else 0
                quality_rate = np.random.uniform(0.90, 0.99)
                good_parts = int(total_production * quality_rate) if total_production > 0 else 0
                availability = actual_runtime / planned_runtime_min
                performance = (total_production * ideal_cycle_time_sec / 60) / actual_runtime if actual_runtime > 0 else 0
                quality = good_parts / total_production if total_production > 0 else 1
                oee = min(availability * performance * quality, 1.0)
                downtime_reasons = ['Mechanical Failure', 'Setup/Adjust', 'Material Shortage', 'Power Loss', 'Operator Error', 'Other']
                downtime_reason = np.random.choice(downtime_reasons) if unplanned_downtime > 0 else 'None'
                data.append({
                    'Date': current_date.date(),
                    'Machine': f'Machine-{machine_id}',
                    'Shift': f'Shift-{shift}',
                    'Planned_Runtime_min': planned_runtime_min,
                    'Unplanned_Downtime_min': unplanned_downtime,
                    'Actual_Runtime_min': actual_runtime,
                    'Total_Production': total_production,
                    'Good_Parts': good_parts,
                    'Scrap': total_production - good_parts,
                    'Availability': min(availability, 1.0),
                    'Performance': min(performance, 1.0),
                    'Quality': min(quality, 1.0),
                    'OEE': oee,
                    'Downtime_Reason': downtime_reason
                })
    return pd.DataFrame(data)

def create_mock_quality_data(days=30, batches_per_day=12):
    np.random.seed(42)
    data = []
    start_date = datetime.today() - timedelta(days=days)
    target_temp = 150.0
    target_pressure = 50.0
    target_speed = 120.0
    for day in range(days):
        current_date = start_date + timedelta(days=day)
        for batch in range(1, batches_per_day + 1):
            temp = np.random.normal(loc=target_temp, scale=5.0)
            pressure = np.random.normal(loc=target_pressure, scale=3.0)
            speed = np.random.normal(loc=target_speed, scale=8.0)
            if np.random.rand() < 0.05:
                temp += np.random.choice([-15, +15])
            if np.random.rand() < 0.03:
                pressure += np.random.choice([-10, +10])
            temp_dev = abs(temp - target_temp)
            press_dev = abs(pressure - target_pressure)
            speed_dev = abs(speed - target_speed)
            defect_prob = 0.02 + 0.001 * (temp_dev + press_dev + speed_dev)
            has_defect = np.random.rand() < min(defect_prob, 0.3)
            defect_count = np.random.poisson(2) if has_defect else 0
            causes = []
            if temp_dev > 10: causes.append("Temp Deviation")
            if press_dev > 8: causes.append("Pressure Drift")
            if speed_dev > 15: causes.append("Speed Variance")
            if not causes and has_defect: causes.append("Operator Error")
            root_cause = ", ".join(causes) if causes else "None"
            data.append({
                'Timestamp': current_date + timedelta(minutes=batch * 10),
                'Batch_ID': f"B{day*100 + batch:04d}",
                'Temperature_C': round(temp, 2),
                'Pressure_PSI': round(pressure, 2),
                'Line_Speed_RPM': round(speed, 2),
                'Defect_Count': defect_count,
                'Total_Units': 100,
                'Defect_Rate': defect_count / 100,
                'Has_Defect': int(has_defect),
                'Root_Cause': root_cause if has_defect else "None"
            })
    return pd.DataFrame(data)

def create_mock_traceability_data(num_finished=200):
    np.random.seed(42)
    data = []
    operators = [f"OP-{i:02d}" for i in range(1, 6)]
    machines = [f"Machine-{i}" for i in range(1, 4)]
    raw_materials = [f"RM-{i}" for i in range(1, 6)]
    subassemblies = [f"SA-{i}" for i in range(1, 4)]
    start_time = datetime.now() - timedelta(days=10)
    for i in range(num_finished):
        batch_id = f"FG-{1000 + i}"
        sa_used = np.random.choice(subassemblies)
        rm1 = np.random.choice(raw_materials)
        rm2 = np.random.choice([r for r in raw_materials if r != rm1])
        bom_design = {"sub_assembly": "SA-1", "raw_material_1": "RM-1", "raw_material_2": "RM-2"}
        as_built = {"sub_assembly": sa_used, "raw_material_1": rm1, "raw_material_2": rm2}
        as_designed = (sa_used == "SA-1") and (rm1 == "RM-1") and (rm2 == "RM-2")
        timestamp = start_time + timedelta(minutes=i * 8)
        data.append({
            "Finished_Good_ID": batch_id,
            "Sub_Assembly_ID": sa_used,
            "Raw_Material_1": rm1,
            "Raw_Material_2": rm2,
            "Operator": np.random.choice(operators),
            "Machine": np.random.choice(machines),
            "Timestamp": timestamp,
            "As_Designed": as_designed,
            "BOM_Design_JSON": json.dumps(bom_design),
            "As_Built_JSON": json.dumps(as_built)
        })
    return pd.DataFrame(data)

def create_mock_energy_data(days=14, machines=3):
    np.random.seed(42)
    data = []
    start_date = datetime.today() - timedelta(days=days)
    for day in range(days):
        current_date = start_date + timedelta(days=day)
        for shift in [1, 2, 3]:
            for machine_id in range(1, machines + 1):
                if shift == 1: units = np.random.poisson(120)
                elif shift == 2: units = np.random.poisson(90)
                else: units = np.random.poisson(60)
                active_energy = units * np.random.uniform(0.8, 1.2)
                idle_energy = np.random.uniform(10, 25)
                total_energy = active_energy + idle_energy
                data.append({
                    "Date": current_date.date(),
                    "Shift": f"Shift-{shift}",
                    "Machine": f"Machine-{machine_id}",
                    "Units_Produced": max(0, units),
                    "Total_Energy_kWh": round(total_energy, 1),
                    "Idle_Energy_kWh": round(idle_energy, 1),
                    "Active_Energy_kWh": round(active_energy, 1)
                })
    return pd.DataFrame(data)

def create_mock_pm_data(days=30, machines=6):
    np.random.seed(42)
    data = []
    start_date = datetime.today() - timedelta(days=days)
    for machine_id in range(1, machines + 1):
        last_maintenance = start_date - timedelta(days=np.random.randint(5, 20))
        for day in range(days):
            current_date = start_date + timedelta(days=day)
            days_since_maint = (current_date - last_maintenance).days
            base_vibration = 2.0 + 0.05 * days_since_maint + np.random.normal(0, 0.3)
            base_temp = 65 + 0.2 * days_since_maint + np.random.normal(0, 1.0)
            cycles = np.random.poisson(150)
            vibration = max(0, base_vibration + (0.5 if np.random.rand() < 0.05 else 0))
            temperature = max(0, base_temp + (5 if np.random.rand() < 0.03 else 0))
            vib_risk = 1.0 if vibration > 4.0 else vibration / 4.0
            temp_risk = 1.0 if temperature > 85 else (temperature - 60) / 25 if temperature > 60 else 0
            cycle_risk = min(cycles / 300, 1.0)
            failure_prob = min(0.8 * vib_risk + 0.15 * temp_risk + 0.05 * cycle_risk, 1.0)
            maintenance_done = (current_date.date() == last_maintenance.date())
            if maintenance_done:
                last_maintenance = current_date
            data.append({
                "Date": current_date.date(),
                "Machine": f"Machine-{machine_id}",
                "Vibration_mm_s": round(vibration, 2),
                "Temperature_C": round(temperature, 1),
                "Cycles": cycles,
                "Failure_Probability": round(failure_prob, 3),
                "Maintenance_Performed": maintenance_done
            })
    return pd.DataFrame(data)

def build_genealogy_graph(df, fg_id):
    G = nx.DiGraph()
    row = df[df['Finished_Good_ID'] == fg_id].iloc[0]
    G.add_node(row['Finished_Good_ID'], layer=0, color='lightgreen')
    G.add_node(row['Sub_Assembly_ID'], layer=1, color='lightblue')
    G.add_node(row['Raw_Material_1'], layer=2, color='lightcoral')
    G.add_node(row['Raw_Material_2'], layer=2, color='lightcoral')
    G.add_edge(row['Sub_Assembly_ID'], row['Finished_Good_ID'])
    G.add_edge(row['Raw_Material_1'], row['Sub_Assembly_ID'])
    G.add_edge(row['Raw_Material_2'], row['Sub_Assembly_ID'])
    return G

# ================================
# MAIN APP
# ================================
st.set_page_config(page_title="Manufacturing Analytics Hub", layout="wide")
st.markdown("""
    <h1 style='text-align: center; color: #1e40af;'>🏭 Manufacturing Analytics Hub</h1>
    <p style='text-align: center; color: #64748b; font-size: 1.1em;'>OEE • Quality • Traceability • Energy • Predictive Maintenance</p>
    <hr>
""", unsafe_allow_html=True)

# Global date filter
st.sidebar.header("⚙️ Global Filters")
date_range = st.sidebar.date_input(
    "Date Range",
    value=[datetime.today().date() - timedelta(days=30), datetime.today().date()],
    min_value=datetime.today().date() - timedelta(days=60),
    max_value=datetime.today().date()
)

# Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Production Performance & OEE",
    "2. Quality & Process Compliance",
    "3. Traceability & Genealogy",
    "4. Energy Efficiency",
    "5. Predictive Maintenance"
])

# Parameter labels for quality
param_labels_qc = {
    'Temperature_C': 'Temperature (°C)',
    'Pressure_PSI': 'Pressure (PSI)',
    'Line_Speed_RPM': 'Line Speed (RPM)'
}

# ================================
# TAB 1: OEE — FULL VISUALS
# ================================
with tab1:
    st.markdown("### 🏭 Production Performance & OEE Analytics")
    df_oee = create_mock_oee_data(days=30, machines=5, shifts=3)
    mask = (df_oee['Date'] >= date_range[0]) & (df_oee['Date'] <= date_range[1])
    filtered_df = df_oee[mask]
    
    if filtered_df.empty:
        st.warning("No OEE data for selected date range.")
    else:
        with st.sidebar.expander("OEE Filters", expanded=False):
            machines = st.multiselect("Machines", filtered_df["Machine"].unique(), default=filtered_df["Machine"].unique(), key="oee_machines")
            shifts = st.multiselect("Shifts", filtered_df["Shift"].unique(), default=filtered_df["Shift"].unique(), key="oee_shifts")
            oee_threshold = st.slider("Highlight Machines Below OEE", 0.0, 1.0, 0.80, 0.05)
        filtered_df = filtered_df[(filtered_df["Machine"].isin(machines)) & (filtered_df["Shift"].isin(shifts))]
        
        if not filtered_df.empty:
            # KPIs
            avg_oee = filtered_df['OEE'].mean()
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Overall OEE", f"{avg_oee:.1%}")
            col2.metric("Avg Availability", f"{filtered_df['Availability'].mean():.1%}")
            col3.metric("Avg Performance", f"{filtered_df['Performance'].mean():.1%}")
            col4.metric("Avg Quality", f"{filtered_df['Quality'].mean():.1%}")
            st.markdown("""
            > **What this shows**: Overall Equipment Effectiveness (OEE) combines **Availability**, **Performance**, and **Quality**.  
            > **Why it matters**: OEE > 85% is world-class. Low OEE reveals opportunities to reduce downtime, speed up cycles, or improve quality.
            """)

            # OEE Trend
            st.markdown("### 📈 OEE Trend & Bottleneck Analysis")
            col_a, col_b = st.columns(2)
            with col_a:
                daily_oee = filtered_df.groupby('Date')['OEE'].mean()
                fig1, ax1 = plt.subplots(figsize=(6, 3.5))
                ax1.plot(daily_oee.index, daily_oee.values, color='#2563eb', linewidth=2.5, marker='o', markersize=3)
                ax1.axhline(y=0.85, color='orange', linestyle='--', label='World Class OEE (85%)')
                ax1.set_ylim(0, 1)
                ax1.set_ylabel('OEE')
                ax1.set_title('Daily OEE Trend', fontweight='bold')
                ax1.legend()
                ax1.grid(True, alpha=0.3)
                fig1.autofmt_xdate()
                st.pyplot(fig1)
                st.markdown("""
                > **What this shows**: Daily average OEE over time. The orange line marks the "world class" benchmark (85%).  
                > **Why it matters**: A declining trend signals emerging issues (e.g., maintenance backlog). Spikes may indicate successful interventions.
                """)
            
            # Machine OEE
            with col_b:
                machine_oee = filtered_df.groupby('Machine')['OEE'].mean().sort_values()
                fig2, ax2 = plt.subplots(figsize=(6, 3.5))
                colors = ['#ef4444' if oee < oee_threshold else '#10b981' for oee in machine_oee.values]
                bars = ax2.barh(machine_oee.index, machine_oee.values, color=colors, edgecolor='white')
                ax2.set_xlim(0, 1)
                ax2.set_xlabel('Average OEE')
                ax2.set_title(f'Machine OEE (Highlight < {oee_threshold:.0%})', fontweight='bold')
                ax2.axvline(x=oee_threshold, color='gray', linestyle='--', alpha=0.7)
                for bar in bars:
                    width = bar.get_width()
                    ax2.text(width + 0.01, bar.get_y() + bar.get_height()/2, f'{width:.1%}', va='center', fontweight='bold')
                st.pyplot(fig2)
                st.markdown(f"""
                > **What this shows**: Average OEE by machine. Machines **below {oee_threshold:.0%}** (red) are underperforming.  
                > **Why it matters**: Identifies **bottlenecks** for root cause analysis, maintenance, or operator retraining.
                """)

            # Downtime Heatmap
            st.markdown("### ⚠️ Chronic Downtime Analysis")
            downtime_data = filtered_df[filtered_df['Downtime_Reason'] != 'None']
            if not downtime_data.empty:
                pivot = downtime_data.groupby(['Machine', 'Downtime_Reason']).size().unstack(fill_value=0)
                fig3, ax3 = plt.subplots(figsize=(10, 5))
                sns.heatmap(
                    pivot,
                    annot=True,
                    fmt="d",
                    cmap="YlOrRd",
                    linewidths=0.5,
                    ax=ax3,
                    cbar_kws={'label': 'Downtime Occurrences'}
                )
                ax3.set_title("Downtime Heatmap: Frequency by Machine & Reason", fontweight='bold', fontsize=14)
                ax3.set_xlabel("Downtime Reason")
                ax3.set_ylabel("Machine")
                st.pyplot(fig3)
                st.markdown("""
                > **What this shows**: How often each downtime reason occurs **by machine**. Darker = more frequent.  
                > **Why it matters**: Reveals **chronic issues** (e.g., "Machine-3 fails due to Material Shortage"). Enables targeted fixes.
                """)
            else:
                st.success("✅ No downtime recorded.")

            # Quality & Scrap
            st.markdown("### 📦 Quality & Scrap Analysis")
            quality_data = filtered_df.groupby('Machine').agg({
                'Total_Production': 'sum',
                'Scrap': 'sum'
            }).reset_index()
            quality_data['Scrap_Rate'] = quality_data['Scrap'] / quality_data['Total_Production']
            fig4, ax4 = plt.subplots(figsize=(10, 4))
            ax4.bar(quality_data['Machine'], quality_data['Total_Production'], label='Total Production', color='#3b82f6')
            ax4_twin = ax4.twinx()
            ax4_twin.plot(quality_data['Machine'], quality_data['Scrap_Rate'], color='#ef4444', marker='D', linewidth=2, label='Scrap Rate')
            ax4.set_ylabel('Units Produced', color='#3b82f6')
            ax4_twin.set_ylabel('Scrap Rate', color='#ef4444')
            ax4.set_title("Production Volume vs. Scrap Rate by Machine", fontweight='bold')
            ax4.legend(loc='upper left')
            ax4_twin.legend(loc='upper right')
            st.pyplot(fig4)
            st.markdown("""
            > **What this shows**: **Total production** (bars) vs. **scrap rate** (line) for each machine.  
            > **Why it matters**: A high-volume machine with high scrap rate is **costing more than it earns**. Focus quality efforts where volume and waste intersect.
            """)

            # Raw Data
            with st.expander("🔍 View Full Dataset"):
                st.dataframe(
                    filtered_df.style.format({
                        'OEE': '{:.1%}',
                        'Availability': '{:.1%}',
                        'Performance': '{:.1%}',
                        'Quality': '{:.1%}',
                    }).background_gradient(subset=['OEE'], cmap='Greens')
                )
                st.markdown("> Use this table to drill into specific dates, shifts, or machines.")

# ================================
# TAB 2: QUALITY — FULL VISUALS
# ================================
with tab2:
    st.markdown("### 🔬 Quality & Process Compliance Analytics")
    df_qual = create_mock_quality_data(days=30, batches_per_day=12)
    df_qual['Date'] = pd.to_datetime(df_qual['Timestamp']).dt.date
    mask = (df_qual['Date'] >= date_range[0]) & (df_qual['Date'] <= date_range[1])
    filtered_df = df_qual[mask]
    
    if filtered_df.empty:
        st.warning("No quality data for selected date range.")
    else:
        min_defects = st.slider("Min Defects per Batch", 0, 10, 1, key="quality_min_defects")
        filtered_df = filtered_df[filtered_df['Defect_Count'] >= min_defects]
        
        if not filtered_df.empty:
            # KPIs
            total_batches = len(filtered_df)
            total_defects = filtered_df['Defect_Count'].sum()
            avg_defect_rate = filtered_df['Defect_Rate'].mean()
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Batches", f"{total_batches:,}")
            col2.metric("Total Defects", f"{total_defects:,}")
            col3.metric("Avg Defect Rate", f"{avg_defect_rate:.1%}")
            st.markdown("""
            > **What this shows**: High-level quality performance.  
            > **Why it matters**: Rising defect rate may indicate process instability or material issues.
            """)

            # SPC Charts
            st.markdown("### 📊 Statistical Process Control (SPC)")
            st.caption("Monitor process stability using control limits (±3σ)")
            params = ['Temperature_C', 'Pressure_PSI', 'Line_Speed_RPM']
            for param in params:
                mean_val = df_qual[param].mean()
                std_val = df_qual[param].std()
                ucl = mean_val + 3 * std_val
                lcl = mean_val - 3 * std_val
                fig, ax = plt.subplots(figsize=(10, 2.5))
                ax.plot(filtered_df['Timestamp'], filtered_df[param], 'o-', markersize=3, alpha=0.8, label=param_labels_qc[param])
                ax.axhline(mean_val, color='green', linestyle='--', label='Mean')
                ax.axhline(ucl, color='red', linestyle=':', label='UCL (3σ)')
                ax.axhline(lcl, color='red', linestyle=':', label='LCL (3σ)')
                ax.fill_between(filtered_df['Timestamp'], lcl, ucl, color='green', alpha=0.1)
                ax.set_ylabel(param_labels_qc[param])
                ax.legend(loc='upper right')
                ax.grid(True, alpha=0.3)
                fig.autofmt_xdate()
                st.pyplot(fig)
                st.markdown(f"""
                > **What this shows**: Real-time **{param_labels_qc[param]}** with statistical control limits. Points outside red lines indicate **special-cause variation**.  
                > **Why it matters**: Required for ISO/AS9100. Prevents defects by catching abnormalities early.
                """)

            # Defect Correlation
            st.markdown("### 🔗 Defect Rate vs. Process Parameters")
            fig, axes = plt.subplots(1, 3, figsize=(15, 4))
            for ax, param in zip(axes, params):
                sns.scatterplot(data=filtered_df, x=param, y='Defect_Rate', hue='Has_Defect', ax=ax, palette={0: 'skyblue', 1: 'red'})
                ax.set_title(f"Defect Rate vs. {param_labels_qc[param]}")
                ax.set_ylabel("Defect Rate")
            st.pyplot(fig)
            st.markdown("""
            > **What this shows**: Relationship between process parameters and defect rate. Red = defective batches.  
            > **Why it matters**: If defects cluster at high/low values (e.g., high temp → more defects), you’ve found a key leverage point.
            """)

            # Root Cause Pareto
            st.markdown("### 🕵️ Root Cause of Quality Failures")
            all_causes = []
            for cause in filtered_df[filtered_df['Root_Cause'] != 'None']['Root_Cause']:
                all_causes.extend([c.strip() for c in cause.split(',')])
            if all_causes:
                from collections import Counter
                cause_counts = pd.Series(Counter(all_causes)).sort_values(ascending=False)
                fig, ax = plt.subplots(figsize=(10, 4))
                bars = ax.bar(cause_counts.index, cause_counts.values, color=sns.color_palette("flare", len(cause_counts)))
                ax.set_title("Frequency of Root Causes (Pareto Analysis)", fontweight='bold')
                ax.set_ylabel("Occurrences")
                ax.set_xlabel("Root Cause")
                plt.xticks(rotation=30, ha='right')
                for bar in bars:
                    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, f'{int(bar.get_height())}', ha='center', va='bottom', fontweight='bold')
                st.pyplot(fig)
                st.markdown("""
                > **What this shows**: Most frequent root causes, sorted highest to lowest (Pareto).  
                > **Why it matters**: Focuses improvement on the **vital few** causes (e.g., “Temp Deviation” = 40% of issues).
                """)
            else:
                st.info("✅ No root causes identified.")

            # Raw Data
            with st.expander("🔍 View Quality Data"):
                st.dataframe(filtered_df[['Timestamp', 'Batch_ID', 'Temperature_C', 'Pressure_PSI', 
                                           'Line_Speed_RPM', 'Defect_Count', 'Defect_Rate', 'Root_Cause']].style.format({
                    'Temperature_C': '{:.2f}',
                    'Pressure_PSI': '{:.2f}',
                    'Line_Speed_RPM': '{:.2f}',
                    'Defect_Rate': '{:.1%}'
                }))
                st.markdown("> Use this to investigate specific batches or prepare for audits.")

# ================================
# TAB 3: TRACEABILITY — FULL VISUALS
# ================================
with tab3:
    st.markdown("### 🔗 Production Traceability & Genealogy Analytics")
    df_trace = create_mock_traceability_data(num_finished=200)
    df_trace['Date'] = pd.to_datetime(df_trace['Timestamp']).dt.date
    mask = (df_trace['Date'] >= date_range[0]) & (df_trace['Date'] <= date_range[1])
    df_trace = df_trace[mask]
    
    if df_trace.empty:
        st.warning("No traceability data for selected date range.")
    else:
        # Executive Summary
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Finished Units", len(df_trace))
        col2.metric("As-Designed Compliance", f"{df_trace['As_Designed'].mean():.1%}")
        st.markdown("""
        > **What this shows**: High-level summary of production volume and design compliance.  
        > **Why it matters**: Low compliance (<100%) indicates BOM deviations that could affect safety or certification.
        """)

        # Recall Simulation
        st.sidebar.header("🚨 Recall Simulation")
        recall_type = st.sidebar.selectbox("Recall By", ["Finished Good", "Sub-Assembly", "Raw Material"], key="trace_recall_type")
        if recall_type == "Finished Good":
            recall_id = st.sidebar.text_input("Enter Finished Good ID", value="FG-1000", key="trace_recall_fg")
        elif recall_type == "Sub-Assembly":
            recall_id = st.sidebar.selectbox("Select Sub-Assembly", df_trace["Sub_Assembly_ID"].unique(), index=1, key="trace_recall_sa")
        else:
            all_raw = sorted(set(df_trace["Raw_Material_1"].tolist() + df_trace["Raw_Material_2"].tolist()))
            recall_id = st.sidebar.selectbox("Select Raw Material", all_raw, index=2, key="trace_recall_rm")

        if recall_type == "Finished Good":
            impacted = df_trace[df_trace['Finished_Good_ID'] == recall_id]
        elif recall_type == "Sub-Assembly":
            impacted = df_trace[df_trace['Sub_Assembly_ID'] == recall_id]
        else:
            impacted = df_trace[(df_trace['Raw_Material_1'] == recall_id) | (df_trace['Raw_Material_2'] == recall_id)]

        col3.metric("Impacted by Recall", len(impacted) if recall_id else 0)

        if recall_id:
            st.markdown(f"### 🚨 Recall Impact: Units Affected by `{recall_id}`")
            if not impacted.empty:
                st.dataframe(impacted[[
                    'Finished_Good_ID', 'Sub_Assembly_ID', 'Raw_Material_1', 'Raw_Material_2',
                    'Operator', 'Machine', 'Timestamp'
                ]].sort_values('Timestamp', ascending=False))
                st.markdown(f"""
                > **What this shows**: All finished goods containing `{recall_id}`, with production context.  
                > **Why it matters**: Enables **rapid quarantine** and **customer notification** within minutes — critical for FDA/ISO compliance.
                """)
            else:
                st.info(f"No units found using `{recall_id}`.")

        # Genealogy Explorer
        st.markdown("### 🔍 Product Genealogy Explorer")
        selected_fg = st.selectbox("Select a Finished Good to Trace", df_trace['Finished_Good_ID'].unique(), index=0, key="trace_selected_fg")
        row = df_trace[df_trace['Finished_Good_ID'] == selected_fg].iloc[0]
        st.markdown(f"#### As-Built for **{selected_fg}**")
        st.json(json.loads(row['As_Built_JSON']))
        st.markdown("#### As-Designed Specification")
        st.json(json.loads(row['BOM_Design_JSON']))
        compliance_status = "Yes" if row['As_Designed'] else "❌ No – Deviation Detected"
        st.markdown(f"✅ **Compliant?** {compliance_status}")
        st.markdown("""
        > **What this shows**: Actual vs. engineering spec for one product.  
        > **Why it matters**: Even small substitutions (e.g., SA-2 vs. SA-1) can void certifications. Required for **design verification** in audits.
        """)

        # Genealogy Tree
        st.markdown("#### Genealogy Tree")
        G = build_genealogy_graph(df_trace, selected_fg)
        plt.figure(figsize=(8, 4))
        pos = nx.multipartite_layout(G, subset_key="layer")
        colors = [G.nodes[n]["color"] for n in G.nodes]
        nx.draw(G, pos, with_labels=True, node_color=colors, node_size=2500, font_size=10, font_weight='bold', edge_color='gray')
        st.pyplot(plt)
        st.markdown("""
        > **What this shows**: Visual assembly hierarchy from raw materials → final product.  
        > **Why it matters**: Provides **instant lineage visibility**. If a raw material is suspect, see affected units in seconds — not hours.
        """)

        # Compliance Trend
        st.markdown("### 📊 Compliance Analysis")
        non_compliant = df_trace[~df_trace['As_Designed']]
        if not non_compliant.empty:
            non_compliant['Plot_Date'] = pd.to_datetime(non_compliant['Timestamp']).dt.date
            daily_noncompliance = non_compliant.groupby('Plot_Date').size()
            fig, ax = plt.subplots(figsize=(10, 4))
            ax.plot(daily_noncompliance.index, daily_noncompliance.values, marker='o', color='crimson')
            ax.set_title("Non-Compliant Units Over Time")
            ax.set_ylabel("Count")
            ax.grid(True, alpha=0.3)
            fig.autofmt_xdate()
            st.pyplot(fig)
            st.markdown("""
            > **What this shows**: Non-compliant units per day. A rising trend indicates worsening process control.  
            > **Why it matters**: Helps detect systemic issues early (e.g., new supplier) and validate corrective actions.
            """)
        else:
            st.success("✅ 100% As-Designed Compliance!")

        # Raw Data
        with st.expander("📥 View Full Traceability Data"):
            st.dataframe(df_trace)
            st.markdown("> This full dataset serves as a **digital thread** for audits — satisfying FDA 21 CFR Part 11, ISO 13485, or AS9100.")

# ================================
# TAB 4: ENERGY — FULL VISUALS
# ================================
with tab4:
    st.markdown("### ⚡ Energy & Resource Efficiency Analytics")
    df_energy = create_mock_energy_data(days=14, machines=3)
    df_energy['Date'] = pd.to_datetime(df_energy['Date'])
    mask = (df_energy['Date'].dt.date >= date_range[0]) & (df_energy['Date'].dt.date <= date_range[1])
    filtered_df = df_energy[mask]
    
    if filtered_df.empty:
        st.warning("No energy data for selected date range.")
    else:
        # ✅ Fixed: Only one expander, no nesting
        with st.sidebar.expander("Energy Filters", expanded=False):
            selected_machines = st.multiselect("Machines", filtered_df["Machine"].unique(), default=filtered_df["Machine"].unique(), key="energy_machines")
            selected_shifts = st.multiselect("Shifts", filtered_df["Shift"].unique(), default=filtered_df["Shift"].unique(), key="energy_shifts")
        filtered_df = filtered_df[
            (filtered_df["Machine"].isin(selected_machines)) &
            (filtered_df["Shift"].isin(selected_shifts))
        ]
        
        if filtered_df.empty:
            st.warning("No data matches filters.")
        else:
            # KPIs
            total_energy = filtered_df["Total_Energy_kWh"].sum()
            total_units = filtered_df["Units_Produced"].sum()
            energy_per_unit = total_energy / total_units if total_units > 0 else 0
            idle_energy_total = filtered_df["Idle_Energy_kWh"].sum()
            idle_pct = idle_energy_total / total_energy if total_energy > 0 else 0

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Energy (kWh)", f"{total_energy:,.0f}")
            col2.metric("Total Units", f"{total_units:,.0f}")
            col3.metric("Energy/Unit (kWh)", f"{energy_per_unit:.2f}")
            col4.metric("Idle Energy Waste", f"{idle_pct:.1%}")
            st.markdown("""
            > **What this shows**: Key energy efficiency metrics.  
            > **Why it matters**: Idle energy = pure waste. Lower energy/unit supports ESG goals and reduces costs.
            """)

            # Energy per Unit Trend
            st.markdown("### 📈 Energy Intensity Over Time")
            daily = filtered_df.groupby("Date").agg(
                Total_Energy=("Total_Energy_kWh", "sum"),
                Total_Units=("Units_Produced", "sum")
            ).reset_index()
            daily["Energy_per_Unit"] = daily["Total_Energy"] / daily["Total_Units"].replace(0, np.nan)
            fig, ax = plt.subplots(figsize=(10, 4))
            ax.plot(daily["Date"], daily["Energy_per_Unit"], marker="o", linewidth=2, color="#8b5cf6")
            ax.set_ylabel("Energy per Unit (kWh)")
            ax.set_title("Daily Energy Intensity Trend")
            ax.grid(True, alpha=0.3)
            fig.autofmt_xdate()
            st.pyplot(fig)
            st.markdown("""
            > **What this shows**: Energy needed to produce one unit over time.  
            > **Why it matters**: Validates impact of energy-saving initiatives. Rising trend = investigate.
            """)

            # Benchmarking
            st.markdown("### 🆚 Benchmarking")
            tab_a, tab_b = st.tabs(["By Machine", "By Shift"])
            with tab_a:
                machine_perf = filtered_df.groupby("Machine").agg(
                    Total_Energy=("Total_Energy_kWh", "sum"),
                    Total_Units=("Units_Produced", "sum")
                )
                machine_perf["Energy_per_Unit"] = machine_perf["Total_Energy"] / machine_perf["Total_Units"]
                machine_perf = machine_perf.sort_values("Energy_per_Unit", ascending=False)
                fig, ax = plt.subplots(figsize=(8, 4))
                bars = ax.bar(machine_perf.index, machine_perf["Energy_per_Unit"], color="#6366f1")
                ax.set_ylabel("Energy per Unit (kWh)")
                ax.set_title("Energy Efficiency by Machine (Lower is Better)")
                for bar in bars:
                    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height(), f'{bar.get_height():.2f}',
                            ha='center', va='bottom', fontweight='bold')
                st.pyplot(fig)
            with tab_b:
                shift_perf = filtered_df.groupby("Shift").agg(
                    Total_Energy=("Total_Energy_kWh", "sum"),
                    Total_Units=("Units_Produced", "sum")
                )
                shift_perf["Energy_per_Unit"] = shift_perf["Total_Energy"] / shift_perf["Total_Units"]
                shift_perf = shift_perf.sort_values("Energy_per_Unit", ascending=False)
                fig, ax = plt.subplots(figsize=(8, 4))
                bars = ax.bar(shift_perf.index, shift_perf["Energy_per_Unit"], color="#10b981")
                ax.set_ylabel("Energy per Unit (kWh)")
                ax.set_title("Energy Efficiency by Shift (Lower is Better)")
                for bar in bars:
                    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height(), f'{bar.get_height():.2f}',
                            ha='center', va='bottom', fontweight='bold')
                st.pyplot(fig)
            st.markdown("""
            > **What this shows**: Energy efficiency across machines and shifts.  
            > **Why it matters**: Identifies best practices (e.g., Shift-2 uses 20% less energy) and underperformers for coaching.
            """)

            # Idle Energy
            st.markdown("### 🔌 Idle Energy Waste")
            idle_by_machine = filtered_df.groupby("Machine").agg(
                Idle_Energy=("Idle_Energy_kWh", "sum"),
                Total_Energy=("Total_Energy_kWh", "sum")
            )
            idle_by_machine["Idle_%"] = idle_by_machine["Idle_Energy"] / idle_by_machine["Total_Energy"]
            fig, ax = plt.subplots(figsize=(10, 4))
            ax.bar(idle_by_machine.index, idle_by_machine["Idle_%"], color="#f59e0b")
            ax.set_ylabel("Idle Energy %")
            ax.set_title("Proportion of Energy Wasted While Idle")
            ax.set_ylim(0, 1)
            for i, v in enumerate(idle_by_machine["Idle_%"]):
                ax.text(i, v + 0.02, f"{v:.1%}", ha='center', fontweight='bold')
            st.pyplot(fig)
            st.markdown("""
            > **What this shows**: % of energy used while not producing.  
            > **Why it matters**: High idle % suggests opportunities for auto-shutdown or better scheduling.
            """)

            # Raw Data
            with st.expander("📥 View Full Data"):
                st.dataframe(filtered_df, use_container_width=True)

# ================================
# TAB 5: PREDICTIVE MAINTENANCE — FULL VISUALS
# ================================
with tab5:
    st.markdown("### 🔧 Predictive Maintenance Analytics")
    df_pm = create_mock_pm_data(days=30, machines=6)
    df_pm['Date'] = pd.to_datetime(df_pm['Date'])
    mask = (df_pm['Date'].dt.date >= date_range[0]) & (df_pm['Date'].dt.date <= date_range[1])
    filtered_df = df_pm[mask]
    
    if filtered_df.empty:
        st.warning("No PM data for selected date range.")
    else:
        with st.sidebar.expander("PM Filters", expanded=False):
            selected_machines = st.multiselect("Machines", filtered_df["Machine"].unique(), default=filtered_df["Machine"].unique(), key="pm_machines")
            risk_threshold = st.slider("Failure Probability Threshold", 0.0, 1.0, 0.5, 0.05, key="pm_risk_threshold")
        filtered_df = filtered_df[filtered_df["Machine"].isin(selected_machines)]
        
        if filtered_df.empty:
            st.warning("No data for selected machines.")
        else:
            # Executive Summary
            high_risk_machines = filtered_df[filtered_df["Failure_Probability"] >= risk_threshold]["Machine"].nunique()
            total_machines = filtered_df["Machine"].nunique()
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Machines", total_machines)
            col2.metric("High-Risk Machines", high_risk_machines)
            col3.metric("Avg Failure Probability", f"{filtered_df['Failure_Probability'].mean():.1%}")
            st.markdown("""
            > **What this shows**: Current risk exposure across your asset base.  
            > **Why it matters**: Proactively addressing high-risk machines prevents unplanned downtime and avoids costly emergency repairs.
            """)

            # Asset Prioritization
            st.markdown("### 🚨 Asset Prioritization")
            latest_data = filtered_df.sort_values("Date").groupby("Machine").tail(1)
            fig, ax = plt.subplots(figsize=(10, 5))
            bars = ax.barh(latest_data["Machine"], latest_data["Failure_Probability"], 
                           color=['#ef4444' if p >= risk_threshold else '#10b981' for p in latest_data["Failure_Probability"]])
            ax.set_xlabel("Failure Probability")
            ax.set_title("Current Failure Risk by Machine (Higher = More Urgent)")
            ax.axvline(x=risk_threshold, color='gray', linestyle='--', label=f'Threshold ({risk_threshold:.0%})')
            ax.legend()
            for bar in bars:
                width = bar.get_width()
                ax.text(width + 0.02, bar.get_y() + bar.get_height()/2, f'{width:.1%}', 
                        va='center', fontweight='bold')
            st.pyplot(fig)
            st.markdown(f"""
            > **What this shows**: Each machine’s **current predicted failure probability**. Machines in **red** exceed your risk threshold ({risk_threshold:.0%}).  
            > **Why it matters**: Enables **risk-based work scheduling** — focus maintenance crews on assets most likely to fail next.
            """)

            # Sensor Trends
            st.markdown("### 📈 Sensor Trends & Anomalies")
            selected_machine = st.selectbox("Select Machine to Inspect", selected_machines, index=0, key="pm_inspect_machine")
            machine_data = filtered_df[filtered_df["Machine"] == selected_machine].sort_values("Date")
            fig, ax1 = plt.subplots(figsize=(12, 5))
            color = 'tab:blue'
            ax1.set_xlabel('Date')
            ax1.set_ylabel('Vibration (mm/s) & Temperature (°C)', color=color)
            ax1.plot(machine_data["Date"], machine_data["Vibration_mm_s"], label="Vibration", color='blue', marker='o')
            ax1.plot(machine_data["Date"], machine_data["Temperature_C"], label="Temperature", color='cyan', marker='s')
            ax1.tick_params(axis='y', labelcolor=color)
            ax1.grid(True, alpha=0.3)
            ax2 = ax1.twinx()
            color = 'tab:red'
            ax2.set_ylabel('Failure Probability', color=color)
            ax2.plot(machine_data["Date"], machine_data["Failure_Probability"], label="Failure Probability", 
                     color='red', linewidth=2, marker='D')
            ax2.tick_params(axis='y', labelcolor=color)
            maint_dates = machine_data[machine_data["Maintenance_Performed"]]["Date"]
            for d in maint_dates:
                ax1.axvline(x=d, color='green', linestyle='--', alpha=0.7, label='Maintenance' if d == maint_dates.iloc[0] else "")
            fig.tight_layout()
            fig.legend(loc="upper left", bbox_to_anchor=(0.1, 0.9))
            fig.autofmt_xdate()
            st.pyplot(fig)
            st.markdown("""
            > **What this shows**: Sensor trends (vibration, temperature) and predicted failure probability over time. Green lines = past maintenance.  
            > **Why it matters**: Reveals how maintenance reduces risk and whether sensors show **early warning signs** (e.g., rising vibration before failure).
            """)

            # Maintenance Impact
            st.markdown("### 🔧 Maintenance Impact Analysis")
            machines_with_maint = filtered_df[filtered_df["Maintenance_Performed"]]["Machine"].unique()
            if len(machines_with_maint) > 0:
                impact_data = []
                for machine in machines_with_maint:
                    m_df = filtered_df[filtered_df["Machine"] == machine].sort_values("Date")
                    maint_idx = m_df[m_df["Maintenance_Performed"]].index
                    if len(maint_idx) > 0:
                        idx = maint_idx[0]
                        if idx > 0 and idx + 3 < len(m_df):
                            pre_avg = m_df.loc[:idx-1, "Failure_Probability"].mean()
                            post_avg = m_df.loc[idx+1:idx+3, "Failure_Probability"].mean()
                            impact_data.append({"Machine": machine, "Pre_Maint": pre_avg, "Post_Maint": post_avg})
                if impact_:
                    impact_df = pd.DataFrame(impact_data)
                    fig, ax = plt.subplots(figsize=(10, 4))
                    x = np.arange(len(impact_df))
                    width = 0.35
                    ax.bar(x - width/2, impact_df["Pre_Maint"], width, label='Before Maintenance', color='#f87171')
                    ax.bar(x + width/2, impact_df["Post_Maint"], width, label='After (3 days)', color='#34d399')
                    ax.set_ylabel('Avg Failure Probability')
                    ax.set_title('Maintenance Impact on Failure Risk')
                    ax.set_xticks(x)
                    ax.set_xticklabels(impact_df["Machine"])
                    ax.legend()
                    st.pyplot(fig)
                    st.markdown("""
                    > **What this shows**: Average failure probability **before** vs. **after** maintenance.  
                    > **Why it matters**: Demonstrates **ROI of maintenance**. Effective work should reduce predicted risk — if not, investigate.
                    """)
                else:
                    st.info("Not enough data to assess maintenance impact.")
            else:
                st.info("✅ No maintenance events recorded.")

            # Raw Data
            with st.expander("🔍 View Sensor & Prediction Data"):
                st.dataframe(filtered_df.sort_values(["Machine", "Date"], ascending=[True, False]))
                st.markdown("> Use this data to export work orders or feed into your CMMS/EAM system.")

# ================================
# FOOTER
# ================================
st.markdown("<hr><p style='text-align: center; color: #94a3b8;'>Manufacturing Analytics Hub • Unified View of Shop Floor Performance</p>", unsafe_allow_html=True)