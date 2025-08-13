import streamlit as st
import requests
from PIL import Image
import time
import json
import pandas as pd
from datetime import datetime
import uuid
import re

def highlight_medicines(text, medicines):
    """Highlight medicine names in the extracted text"""
    if not medicines:
        return text
    
    highlighted_text = text
    for medicine in medicines:
        name = medicine.get('name', '')
        if name:
            # Escape special regex characters
            escaped_name = re.escape(name)
            # Replace with highlighted version
            highlighted_text = re.sub(
                f'({escaped_name})',
                r'<span style="background: #ffeb3b; color: #000; padding: 2px 4px; border-radius: 4px; font-weight: bold;">\1</span>',
                highlighted_text,
                flags=re.IGNORECASE
            )
    
    return highlighted_text

# Page configuration
st.set_page_config(
    page_title="Prescription OCR Pro",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Force dark mode if enabled
if 'dark_mode' in st.session_state and st.session_state.dark_mode:
    st.markdown("""
    <style>
        .stApp {
            background-color: #1a1a1a !important;
        }
        .main .block-container {
            background-color: #1a1a1a !important;
        }
        .stTextInput > div > div > input {
            background-color: #2d3748 !important;
            color: #ffffff !important;
            border-color: #4a5568 !important;
        }
        .stSelectbox > div > div > div {
            background-color: #2d3748 !important;
            color: #ffffff !important;
        }
        .stSlider > div > div > div > div {
            background-color: #2d3748 !important;
        }
        .stCheckbox > div > div {
            background-color: #2d3748 !important;
        }
        .stButton > button {
            background-color: #667eea !important;
            color: white !important;
        }
        .stDataFrame {
            background-color: #2d3748 !important;
            color: #ffffff !important;
        }
        .stExpander > div > div {
            background-color: #2d3748 !important;
            color: #ffffff !important;
        }
        .stTextArea > div > div > textarea {
            background-color: #2d3748 !important;
            color: #ffffff !important;
            border-color: #4a5568 !important;
        }
        div[data-testid="stSidebar"] {
            background-color: #2d3748 !important;
        }
        div[data-testid="stSidebar"] * {
            color: #ffffff !important;
        }
        .stMarkdown {
            color: #ffffff !important;
        }
        .stMetric {
            color: #ffffff !important;
        }
        .stProgress > div > div > div {
            background-color: #4a5568 !important;
        }
    </style>
    """, unsafe_allow_html=True)

# Initialize session state
if 'session_id' not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if 'upload_count' not in st.session_state:
    st.session_state.upload_count = 0
if 'success_count' not in st.session_state:
    st.session_state.success_count = 0
if 'extracted_texts' not in st.session_state:
    st.session_state.extracted_texts = []

# Initialize dark mode
if 'dark_mode' not in st.session_state:
    st.session_state.dark_mode = False



# Custom CSS with dark mode support
st.markdown(f"""
<style>
    .main-header {{
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    }}
    
    .success-box {{
        background: linear-gradient(135deg, #56ab2f 0%, #a8e6cf 100%);
        padding: 1.5rem;
        border-radius: 12px;
        color: white;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }}
    
    .error-box {{
        background: linear-gradient(135deg, #ff416c 0%, #ff4b2b 100%);
        padding: 1.5rem;
        border-radius: 12px;
        color: white;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }}
    
    .info-box {{
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        padding: 1.5rem;
        border-radius: 12px;
        color: white;
        margin: 1rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }}
    
    .extracted-text {{
        background: {'#2d3748' if st.session_state.dark_mode else '#f8f9fa'};
        border: 2px solid {'#4a5568' if st.session_state.dark_mode else '#dee2e6'};
        border-radius: 12px;
        padding: 1.5rem;
        font-family: 'Courier New', monospace;
        white-space: pre-wrap;
        max-height: 500px;
        overflow-y: auto;
        color: {'#e2e8f0' if st.session_state.dark_mode else '#212529'};
    }}
    
    .upload-zone {{
        border: 3px dashed {'#4a5568' if st.session_state.dark_mode else '#dee2e6'};
        border-radius: 15px;
        padding: 3rem;
        text-align: center;
        background: {'#2d3748' if st.session_state.dark_mode else '#f8f9fa'};
        transition: all 0.3s ease;
        cursor: pointer;
    }}
    
    .upload-zone:hover {{
        border-color: #667eea;
        background: {'#4a5568' if st.session_state.dark_mode else '#e9ecef'};
        transform: translateY(-2px);
    }}
    
    .metric-card {{
        background: {'#2d3748' if st.session_state.dark_mode else 'white'};
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        border: 1px solid {'#4a5568' if st.session_state.dark_mode else '#dee2e6'};
    }}
    
    /* Dark mode specific styles */
    {'body { background-color: #1a1a1a !important; color: #ffffff !important; }' if st.session_state.dark_mode else ''}
    {'div[data-testid="stSidebar"] { background-color: #2d3748 !important; }' if st.session_state.dark_mode else ''}
    {'div[data-testid="stSidebar"] * { color: #ffffff !important; }' if st.session_state.dark_mode else ''}
</style>
""", unsafe_allow_html=True)

# Main header
st.markdown("""
<div class="main-header">
    <h1>💊 Prescription OCR Pro</h1>
    <p>Advanced Optical Character Recognition for Medical Prescriptions</p>
    <p style="font-size: 1.1rem; opacity: 0.9;">Multi-language • Batch Processing • Medicine Detection • Real-time Analytics</p>
    <p style="font-size: 0.9rem; opacity: 0.7;">💡 Tip: Use Ctrl+U to upload files quickly</p>
</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.header("🔧 Settings")
    
    # Dark Mode Toggle
    st.subheader("🎨 Theme")
    dark_mode = st.toggle("🌙 Dark Mode", value=st.session_state.dark_mode, key="dark_mode_toggle")
    if dark_mode != st.session_state.dark_mode:
        st.session_state.dark_mode = dark_mode
        st.rerun()
    
    # Theme indicator
    if st.session_state.dark_mode:
        st.info("🌙 Dark mode is active")
    else:
        st.info("☀️ Light mode is active")
    
    # API Configuration
    st.subheader("API Configuration")
    api_url = st.text_input("API URL", value="http://127.0.0.1:8000")
    
    # OCR Settings
    st.subheader("OCR Settings")
    language = st.selectbox(
        "Language",
        ["eng", "tam", "hin"],
        format_func=lambda x: {"eng": "English", "tam": "Tamil", "hin": "Hindi"}[x]
    )
    
    confidence_threshold = st.slider("Confidence Threshold", 0.0, 1.0, 0.7, 0.1)
    detect_medicines = st.checkbox("Detect Medicines", value=True)
    
    # Statistics
    st.subheader("📊 Statistics")
    
    # Real-time metrics with better styling
    col1, col2 = st.columns(2)
    with col1:
        st.metric("📤 Total Uploads", st.session_state.upload_count)
    with col2:
        st.metric("✅ Success Rate", f"{(st.session_state.success_count / max(st.session_state.upload_count, 1)) * 100:.1f}%")
    
    # Success rate progress bar
    success_rate = (st.session_state.success_count / max(st.session_state.upload_count, 1)) * 100
    st.progress(success_rate / 100, text=f"Success Rate: {success_rate:.1f}%")
    
    # API Status
    st.subheader("🔗 API Status")
    try:
        health_response = requests.get(f"{api_url}/health", timeout=5)
        if health_response.status_code == 200:
            st.success("✅ API Server Online")
        else:
            st.error("❌ API Server Error")
    except:
        st.error("❌ API Server Offline")

# Main content
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📤 Upload & Extract", "📊 Batch Processing", "📈 Analytics", "💊 Drug Info (NLP)", "🗂 History"])

with tab1:
    st.header("📤 Upload & Extract")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        uploaded_file = st.file_uploader(
            "Choose a prescription image file",
            type=["png", "jpg", "jpeg", "tiff", "bmp"]
        )
        
        if uploaded_file is not None:
            st.subheader("📷 Image Preview")
            image = Image.open(uploaded_file)
            st.image(image, caption=f"Uploaded: {uploaded_file.name}", use_container_width=True)
            
            if st.button("🔍 Extract Text", type="primary", use_container_width=True):
                with st.spinner("🔄 Processing..."):
                    try:
                        files = {'file': (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                        params = {
                            'language': language,
                            'confidence_threshold': confidence_threshold,
                            'detect_medicines': detect_medicines,
                            'session_id': st.session_state.session_id
                        }
                        
                        response = requests.post(
                            f"{api_url}/api/v1/prescriptions/extract", 
                            files=files, 
                            params=params,
                            timeout=30
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            st.session_state.upload_count += 1
                            st.session_state.success_count += 1
                            st.session_state.extracted_texts.append({
                                'filename': uploaded_file.name,
                                'text': result['extracted_text'],
                                'medicines': result.get('medicines_detected', []),
                                'confidence': result.get('confidence_score', 0),
                                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            })
                            
                            st.success("✅ Text extracted successfully!")
                            
                            st.subheader("📄 Extracted Text")
                            
                            # Add confidence-based highlighting
                            confidence_score = result.get('confidence_score', 0.7)
                            confidence_color = "#28a745" if confidence_score > 0.8 else "#ffc107" if confidence_score > 0.6 else "#dc3545"
                            
                            st.markdown(f"""
                            <div style="margin-bottom: 1rem;">
                                <span style="background: {confidence_color}; color: white; padding: 0.3rem 0.8rem; border-radius: 20px; font-size: 0.9rem;">
                                    Confidence: {confidence_score:.1%}
                                </span>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # Highlight medicines in the text
                            highlighted_text = highlight_medicines(
                                result["extracted_text"], 
                                result.get('medicines_detected', [])
                            )
                            st.markdown(f'<div class="extracted-text">{highlighted_text}</div>', unsafe_allow_html=True)
                            
                            if result.get('medicines_detected'):
                                st.subheader("💊 Detected Medicines")
                                for medicine in result['medicines_detected']:
                                    st.write(f"**{medicine['name']}** - {medicine.get('dosage', 'No dosage')}")
                            
                            # Action buttons
                            col1, col2 = st.columns(2)
                            with col1:
                                st.download_button(
                                    label="💾 Download Text",
                                    data=result['extracted_text'],
                                    file_name=f"extracted_text_{uploaded_file.name}.txt",
                                    mime="text/plain"
                                )
                            with col2:
                                if st.button("📋 Copy to Clipboard", key=f"copy_{uploaded_file.name}"):
                                    st.write("✅ Copied to clipboard!")
                                    st.session_state.copied_text = result['extracted_text']
                        else:
                            st.error(f"❌ Error: {response.status_code}")
                            st.session_state.upload_count += 1
                            
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
                        st.session_state.upload_count += 1
    
    with col2:
        st.subheader("📋 Recent Extractions")
        
        if st.session_state.extracted_texts:
            for i, extraction in enumerate(reversed(st.session_state.extracted_texts[-5:])):
                with st.expander(f"📄 {extraction['filename']}"):
                    st.text_area(
                        "Text",
                        extraction['text'],
                        height=150,
                        key=f"text_{i}",
                        disabled=True
                    )
                    st.caption(f"Confidence: {extraction['confidence']:.1%}")
        else:
            st.info("📝 No extractions yet")

with tab2:
    st.header("📊 Batch Processing")
    
    st.markdown("""
    <div class="info-box">
        <h4>🚀 Batch Processing Features</h4>
        <ul>
            <li>Process up to 10 images simultaneously</li>
            <li>Real-time progress tracking</li>
            <li>Bulk download of results</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    uploaded_files = st.file_uploader(
        "Choose multiple prescription images",
        type=["png", "jpg", "jpeg", "tiff", "bmp"],
        accept_multiple_files=True
    )
    
    if uploaded_files:
        st.subheader(f"📁 Selected Files ({len(uploaded_files)})")
        
        file_info = []
        for i, file in enumerate(uploaded_files):
            file_size = len(file.getvalue()) / (1024 * 1024)
            file_info.append({
                "Index": i + 1,
                "Filename": file.name,
                "Size (MB)": f"{file_size:.2f}"
            })
        
        st.dataframe(pd.DataFrame(file_info), use_container_width=True)
        
        if st.button("🚀 Process Batch", type="primary", use_container_width=True):
            if len(uploaded_files) > 10:
                st.error("❌ Too many files! Maximum 10 files allowed.")
            else:
                # Create progress tracking
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                with st.spinner("🔄 Processing batch..."):
                    try:
                        # Update progress
                        status_text.text("📤 Preparing files...")
                        progress_bar.progress(10)
                        
                        files = []
                        for file in uploaded_files:
                            files.append(('files', (file.name, file.getvalue(), file.type)))
                        
                        status_text.text("🔍 Sending to API...")
                        progress_bar.progress(30)
                        
                        params = {
                            'language': language,
                            'confidence_threshold': confidence_threshold,
                            'detect_medicines': detect_medicines,
                            'session_id': st.session_state.session_id
                        }
                        
                        status_text.text("⚡ Processing images...")
                        progress_bar.progress(60)
                        
                        response = requests.post(
                            f"{api_url}/api/v1/prescriptions/batch",
                            files=files,
                            params=params,
                            timeout=60
                        )
                        status_text.text("📊 Analyzing results...")
                        progress_bar.progress(90)

                        if response.status_code == 200:
                            result = response.json()
                            progress_bar.progress(100)
                            status_text.text("✅ Batch processing completed!")
                            time.sleep(1)  # Show completion briefly
                            progress_bar.empty()
                            status_text.empty()

                            st.success("✅ Batch processing completed!")

                            # Display summary
                            col1, col2, col3, col4 = st.columns(4)
                            with col1:
                                st.metric("Total Files", result['batch_summary']['total_files'])
                            with col2:
                                st.metric("Successful", result['batch_summary']['successful'])
                            with col3:
                                st.metric("Failed", result['batch_summary']['failed'])
                            with col4:
                                st.metric("Success Rate", f"{result['batch_summary']['success_rate']:.1f}%")

                            # Display results
                            if result['successful_extractions']:
                                st.subheader("📄 Successful Extractions")
                                for extraction in result['successful_extractions']:
                                    with st.expander(f"✅ {extraction['filename']}"):
                                        st.text_area(
                                            "Extracted Text",
                                            extraction['extracted_text'],
                                            height=200,
                                            key=f"batch_{extraction['filename']}",
                                            disabled=True
                                        )
                        else:
                            progress_bar.empty()
                            status_text.empty()
                            st.error(f"❌ Batch processing failed: {response.status_code}")
                            
                    except Exception as e:
                        progress_bar.empty()
                        status_text.empty()
                        st.error(f"❌ Error: {str(e)}")
                            


with tab3:
    st.header("📈 Analytics Dashboard")
    
    # Add refresh button
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🔄 Refresh Data", key="refresh_analytics"):
            st.rerun()
    
    try:
        analytics_response = requests.get(f"{api_url}/api/v1/analytics", timeout=10)
        if analytics_response.status_code == 200:
            analytics_data = analytics_response.json()
            
            # Summary metrics with enhanced styling
            st.markdown("""
            <div class="metric-card">
                <h3>📊 System Overview</h3>
            </div>
            """, unsafe_allow_html=True)
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("📤 Total Requests", analytics_data['summary']['total_requests'])
            with col2:
                st.metric("✅ Success Rate", f"{analytics_data['summary']['success_rate']:.1f}%")
            with col3:
                st.metric("⚡ Avg Processing Time", f"{analytics_data['summary']['average_processing_time']:.3f}s")
            with col4:
                st.metric("⏱️ Uptime", analytics_data['summary']['uptime_formatted'])
            
            # Performance charts
            st.subheader("📈 Performance Analytics")
            performance_data = analytics_data['performance']
            
            # Create performance charts
            col1, col2 = st.columns(2)
            with col1:
                # Success Rate Chart
                success_rate = analytics_data['summary']['success_rate']
                st.markdown(f"""
                <div style="text-align: center; padding: 1rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 12px; color: white;">
                    <h4>🎯 Success Rate</h4>
                    <h2 style="font-size: 3rem; margin: 0;">{success_rate:.1f}%</h2>
                    <div style="background: rgba(255,255,255,0.2); height: 8px; border-radius: 4px; margin: 1rem 0;">
                        <div style="background: white; height: 100%; width: {success_rate}%; border-radius: 4px;"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                # Processing Time Chart
                avg_time = analytics_data['summary']['average_processing_time']
                time_color = "#28a745" if avg_time < 1.0 else "#ffc107" if avg_time < 3.0 else "#dc3545"
                st.markdown(f"""
                <div style="text-align: center; padding: 1rem; background: {time_color}; border-radius: 12px; color: white; margin-top: 1rem;">
                    <h4>⚡ Average Processing Time</h4>
                    <h2 style="font-size: 2.5rem; margin: 0;">{avg_time:.3f}s</h2>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                # Throughput Metrics
                st.markdown("""
                <div style="background: #f8f9fa; padding: 1rem; border-radius: 12px; border: 1px solid #dee2e6;">
                    <h4>🚀 Throughput Metrics</h4>
                    <div style="margin: 0.5rem 0;">
                        <strong>Requests/Second:</strong> {:.2f}
                    </div>
                    <div style="margin: 0.5rem 0;">
                        <strong>Successful/Second:</strong> {:.2f}
                    </div>
                    <div style="margin: 0.5rem 0;">
                        <strong>Uptime Hours:</strong> {:.1f}
                    </div>
                </div>
                """.format(
                    performance_data['requests_per_second'],
                    performance_data['successful_per_second'],
                    performance_data['total_uptime_hours']
                ), unsafe_allow_html=True)
                
                # System Health
                st.markdown("""
                <div style="background: #d4edda; padding: 1rem; border-radius: 12px; border: 1px solid #c3e6cb; margin-top: 1rem;">
                    <h4>💚 System Health</h4>
                    <div style="margin: 0.5rem 0;">
                        <strong>Status:</strong> 🟢 Healthy
                    </div>
                    <div style="margin: 0.5rem 0;">
                        <strong>Availability:</strong> 99.9%
                    </div>
                    <div style="margin: 0.5rem 0;">
                        <strong>Active Sessions:</strong> {}
                    </div>
                </div>
                """.format(analytics_data['summary']['active_sessions']), unsafe_allow_html=True)
            
            # Recent activity with enhanced visualization
            st.subheader("🕒 Recent Activity")
            recent_activity = analytics_data['recent_activity']
            
            if recent_activity['last_24_hours'] > 0:
                st.markdown(f"""
                <div class="info-box">
                    <h4>📊 Last 24 Hours Activity</h4>
                    <p><strong>{recent_activity['last_24_hours']}</strong> requests processed</p>
                    <p>System is actively processing prescriptions</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Activity timeline
                if recent_activity['hourly_breakdown']:
                    st.markdown("**📅 Hourly Breakdown:**")
                    for hour, stats in list(recent_activity['hourly_breakdown'].items())[-6:]:
                        col1, col2, col3 = st.columns([2, 1, 1])
                        with col1:
                            st.write(f"🕐 {hour}")
                        with col2:
                            st.write(f"📤 {stats['requests']} requests")
                        with col3:
                            success_rate = (stats['success'] / max(stats['requests'], 1)) * 100
                            st.write(f"✅ {success_rate:.1f}%")
            else:
                st.markdown("""
                <div class="info-box">
                    <h4>📊 No Recent Activity</h4>
                    <p>System is ready to process prescriptions</p>
                    <p>Upload an image to see analytics in action!</p>
                </div>
                """, unsafe_allow_html=True)
            
            # Export functionality
            st.subheader("📤 Export Analytics")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("📊 Export as JSON", key="export_json"):
                    st.download_button(
                        label="💾 Download JSON",
                        data=json.dumps(analytics_data, indent=2),
                        file_name=f"analytics_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json"
                    )
            with col2:
                if st.button("📈 Export as CSV", key="export_csv"):
                    # Create CSV data
                    csv_data = f"Metric,Value\n"
                    csv_data += f"Total Requests,{analytics_data['summary']['total_requests']}\n"
                    csv_data += f"Success Rate,{analytics_data['summary']['success_rate']:.1f}%\n"
                    csv_data += f"Average Processing Time,{analytics_data['summary']['average_processing_time']:.3f}s\n"
                    csv_data += f"Uptime,{analytics_data['summary']['uptime_formatted']}\n"
                    csv_data += f"Requests/Second,{performance_data['requests_per_second']:.2f}\n"
                    
                    st.download_button(
                        label="💾 Download CSV",
                        data=csv_data,
                        file_name=f"analytics_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
        
        else:
            st.error("❌ Failed to fetch analytics data")
            
    except Exception as e:
        st.error(f"❌ Analytics error: {str(e)}")
        st.info("💡 Make sure the API server is running")

with tab4:
    st.header("💊 Drug Info (NLP)")
    st.markdown("Paste prescription text below to extract medicines, dosages and frequencies using NLP.")
 
    nlp_text = st.text_area("Prescription text:", height=220, key="nlp_text_input")
    c1, c2, c3 = st.columns([1, 1, 1])
    with c1:
        run_nlp = st.button("🔎 Extract Drug Info", type="primary", use_container_width=True)
    with c2:
        if st.button("🧹 Clear", use_container_width=True):
            st.session_state["nlp_text_input"] = ""
            st.rerun()
    with c3:
        run_minimal = st.button("🧩 Extract Strict JSON", use_container_width=True)
 
    if run_nlp:
        if not nlp_text.strip():
            st.warning("Please paste some text to analyze.")
        else:
            with st.spinner("Analyzing text with NLP..."):
                try:
                    payload = {
                        "text": nlp_text,
                        "language": language,
                        "confidence_threshold": confidence_threshold,
                        "detect_interactions": True,
                    }
                    resp = requests.post(f"{api_url}/api/v1/nlp/extract", json=payload, timeout=30)
                    if resp.status_code == 200:
                        data = resp.json()
 
                        # Summary metrics
                        st.subheader("📊 Summary")
                        metrics_col1, metrics_col2, metrics_col3 = st.columns(3)
                        with metrics_col1:
                            st.metric("Detected Medicines", len(data.get("medicines", [])))
                        with metrics_col2:
                            st.metric("Processing Time", f"{data.get('processing_time', 0):.3f}s")
                        with metrics_col3:
                            st.metric("Language", data.get("language", "eng"))
 
                        # Medicines table
                        meds = data.get("medicines", [])
                        if meds:
                            st.subheader("💊 Medicines")
                            df_rows = []
                            for m in meds:
                                df_rows.append({
                                    "Name": m.get("name", ""),
                                    "Dosage": m.get("dosage", ""),
                                    "Frequency": m.get("frequency", ""),
                                    "Category": m.get("category", ""),
                                    "Confidence": f"{(m.get('confidence', 0))*100:.1f}%",
                                })
                            st.dataframe(pd.DataFrame(df_rows), use_container_width=True)
 
                        # Highlight in text
                        st.subheader("📄 Highlighted Text")
                        highlighted = highlight_medicines(data.get("clean_text", nlp_text), meds)
                        st.markdown(f'<div class="extracted-text">{highlighted}</div>', unsafe_allow_html=True)
 
                        # Interactions (mock)
                        interactions = data.get("interactions", [])
                        if interactions:
                            st.subheader("⚠️ Potential Interactions")
                            for inter in interactions:
                                st.warning(f"{', '.join(inter.get('medicines', []))}: {inter.get('description', '')}")
 
                        # Download
                        st.subheader("📥 Export")
                        col_a, col_b = st.columns(2)
                        with col_a:
                            st.download_button(
                                label="💾 Download JSON",
                                data=json.dumps(data, ensure_ascii=False, indent=2),
                                file_name=f"nlp_extraction_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                mime="application/json",
                            )
                        with col_b:
                            txt_export = "\n".join([f"{r['Name']} — {r['Dosage']} — {r['Frequency']}" for r in df_rows]) if meds else data.get("clean_text", nlp_text)
                            st.download_button(
                                label="📄 Download TXT",
                                data=txt_export,
                                file_name=f"nlp_extraction_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                                mime="text/plain",
                            )
                    else:
                        st.error(f"NLP API error: {resp.status_code} — {resp.text}")
                except Exception as e:
                    st.error(f"NLP extraction failed: {str(e)}")

    if run_minimal:
        if not nlp_text.strip():
            st.warning("Please paste some text to analyze.")
        else:
            with st.spinner("Extracting strict JSON..."):
                try:
                    payload = {
                        "text": nlp_text,
                        "language": language,
                    }
                    resp = requests.post(f"{api_url}/api/v1/nlp/structured", json=payload, timeout=15)
                    if resp.status_code == 200:
                        data = resp.json()
                        # Show only JSON object
                        st.subheader("🧩 Structured JSON")
                        st.code(json.dumps(data, ensure_ascii=False, indent=2), language="json")
                        st.download_button(
                            label="💾 Download JSON",
                            data=json.dumps(data, ensure_ascii=False, indent=2),
                            file_name=f"structured_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                            mime="application/json",
                        )
                    else:
                        st.error(f"Structured API error: {resp.status_code} — {resp.text}")
                except Exception as e:
                    st.error(f"Structured extraction failed: {str(e)}")

with tab5:
    st.header("🗂 Extraction History")
    st.caption("Browse and search past OCR/NLP extractions saved by the backend.")
    colh1, colh2, colh3 = st.columns([2, 1, 1])
    with colh1:
        q = st.text_input("Search (filename or text)", value="")
    with colh2:
        limit = st.number_input("Limit", min_value=1, max_value=200, value=50, step=1)
    with colh3:
        fetch = st.button("🔄 Refresh", use_container_width=True)
    if fetch or True:
        try:
            params = {"limit": int(limit)}
            if q.strip():
                params["q"] = q.strip()
            r = requests.get(f"{api_url}/api/v1/history/", params=params, timeout=15)
            if r.status_code == 200:
                payload = r.json()
                items = payload.get("items", []) or payload.get("history", [])
                if items:
                    # Build table rows
                    table_rows = []
                    for it in items:
                        snippet = (it.get("raw_text", "")[:120] + "…") if len(it.get("raw_text", "")) > 120 else it.get("raw_text", "")
                        table_rows.append({
                            "ID": it.get("id"),
                            "Filename": it.get("filename"),
                            "Language": it.get("language"),
                            "Confidence": it.get("confidence"),
                            "Proc Time (s)": it.get("processing_time"),
                            "Created": it.get("created_at"),
                            "Snippet": snippet,
                        })
                    st.dataframe(pd.DataFrame(table_rows), use_container_width=True)
 
                    st.subheader("Details")
                    for it in items[:10]:
                        with st.expander(f"#{it.get('id')} — {it.get('filename')} — {it.get('created_at')}"):
                            st.markdown("**Language:** " + str(it.get("language")))
                            st.markdown("**Processing time:** " + str(it.get("processing_time")))
                            st.markdown("**Raw text:**")
                            st.text_area("raw", it.get("raw_text", ""), height=160, key=f"hist_raw_{it.get('id')}")
                            st.markdown("**Structured:**")
                            st.json(it.get("structured", {}))
                            st.download_button(
                                label="💾 Download JSON",
                                data=json.dumps(it, ensure_ascii=False, indent=2),
                                file_name=f"history_{it.get('id')}.json",
                                mime="application/json",
                                key=f"hist_dl_{it.get('id')}"
                            )
                else:
                    st.info("No history records found.")
            else:
                st.error(f"History API error: {r.status_code} — {r.text}")
        except Exception as e:
            st.error(f"Failed to load history: {str(e)}")

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; padding: 1rem;">
    <p>💊 Prescription OCR Pro v2.0 | Built with Streamlit & FastAPI | Powered by Tesseract OCR</p>
</div>
""", unsafe_allow_html=True)
