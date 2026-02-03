"""
Flask web application for alumni outreach tool.
"""
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
import os
import pandas as pd
from dotenv import load_dotenv
import json
from datetime import datetime

from data_processor import DataProcessor
from heuristic_filter import HeuristicFilter
from llm_classifier import LLMClassifier
from email_generator import EmailGenerator
from company_intelligence import CompanyIntelligence

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Use absolute paths to prevent CWD issues
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'uploads')
app.config['RESULTS_FOLDER'] = os.path.join(BASE_DIR, 'results')

# Create necessary folders
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)

# Global state (in production, use proper session management)
processing_state = {
    'stage': 'upload',  # upload, processing, complete
    'progress': 0,
    'message': '',
    'results': None,
    'stats': {}
}


@app.route('/')
def index():
    """Main page."""
    return render_template('index.html')


@app.route('/api/process', methods=['POST'])
def process_alumni():
    """Process alumni data through the pipeline."""
    global processing_state
    
    try:
        # Get form data
        files = request.files.getlist('csv_files')
        target_field = request.form.get('target_field', 'SWE')
        heuristic_threshold = float(request.form.get('heuristic_threshold', 0.2))
        llm_confidence_threshold = float(request.form.get('llm_confidence_threshold', 0.75))
        max_results = int(request.form.get('max_results', 100))
        api_key = request.form.get('api_key', os.getenv('GEMINI_API_KEY'))
        your_name = request.form.get('your_name', os.getenv('YOUR_NAME', 'Jordan'))
        your_cohort = request.form.get('your_cohort', os.getenv('YOUR_COHORT', '2024'))
        meeting_link = request.form.get('meeting_link', os.getenv('MEETING_LINK', 'https://calendly.com/yourname'))
        
        if not api_key:
            return jsonify({'error': 'Gemini API key is required'}), 400
        
        # Save uploaded files
        csv_paths = []
        # Save uploaded files
        csv_paths = []
        for file in files:
            if file and file.filename.endswith('.csv'):
                # Check if user is uploading a result file
                if file.filename.startswith('outreach_list_'):
                    return jsonify({
                        'error': f"❌ Invalid file: '{file.filename}' appears to be a results file, not a source CSV.\n\nPlease upload the original 'Alumni Directory' CSV."
                    }), 400
                
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                csv_paths.append(filepath)
        
        if not csv_paths:
            return jsonify({'error': 'No valid CSV files uploaded'}), 400
        
        # Start processing
        processing_state['stage'] = 'processing'
        processing_state['progress'] = 10
        processing_state['message'] = 'Loading and deduplicating data...'
        
        # 1. Load and deduplicate
        processor = DataProcessor(csv_paths)
        alumni_df = processor.load_and_deduplicate()
        stats = processor.get_stats()
        alumni = processor.export_to_dict()
        
        processing_state['progress'] = 25
        processing_state['message'] = f'Loaded {stats["total_records"]} unique alumni. Enriching with company intelligence...'
        processing_state['stats'] = stats
        
        # 2. Company Intelligence (if enabled)
        # Enrich companies with Gemini
        intel = CompanyIntelligence(api_key=api_key)
        
        def enrichment_callback(current, total, message):
            # Map 0-100% of enrichment to 25-40% of total progress
            progress_pct = 25 + int((current / total) * 15)
            processing_state['progress'] = progress_pct
            processing_state['message'] = message
        
        alumni = intel.batch_enrich(alumni, progress_callback=enrichment_callback)
        
        processing_state['progress'] = 40
        processing_state['message'] = 'Company enrichment complete. Applying heuristic filter...'
        
        # 3. Heuristic filtering
        heuristic = HeuristicFilter(target_field=target_field, min_score=heuristic_threshold)
        filtered_alumni = heuristic.filter_alumni(alumni)
        
        processing_state['progress'] = 50
        processing_state['message'] = f'Filtered to {len(filtered_alumni)} candidates. Running LLM classification...'
        
        # Limit to max_results for LLM processing
        filtered_alumni = filtered_alumni[:max_results]
        
        # 4. LLM Classification
        classifier = LLMClassifier(api_key=api_key, target_field=target_field)
        classified_alumni = classifier.classify_batch(filtered_alumni, prioritize_faang=True)
        
        processing_state['progress'] = 70
        processing_state['message'] = 'Filtering by confidence threshold...'
        
        # Filter by confidence
        high_confidence = [
            person for person in classified_alumni 
            if person.get('llm_match') and person.get('llm_confidence', 0) >= llm_confidence_threshold * 100
        ]
        
        processing_state['progress'] = 80
        processing_state['message'] = f'Found {len(high_confidence)} strong matches. Generating emails...'
        
        # 4. Generate emails for top matches
        email_gen = EmailGenerator(api_key=api_key, your_name=your_name, 
                                   your_cohort=your_cohort, meeting_link=meeting_link)
        
        for i, person in enumerate(high_confidence):
            email = email_gen.generate_email(person, target_field=target_field)
            person['email_subject'] = email['subject']
            person['email_body'] = email['body']
            
            progress = 85 + int((i / len(high_confidence)) * 10)
            processing_state['progress'] = progress
            processing_state['message'] = f'Generating emails... ({i+1}/{len(high_confidence)})'
        
        processing_state['progress'] = 95
        processing_state['message'] = 'Saving results...'
        
        # 5. Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_filename = f'outreach_list_{target_field}_{timestamp}.csv'
        output_path = os.path.join(app.config['RESULTS_FOLDER'], output_filename)
        
        # 4.5 Add detailed metrics for CSV
        for person in high_confidence:
            # 1. Match Score
            person['Match Score'] = person.get('heuristic_score', 0)
            
            # 2. Category
            person['Category'] = target_field
            
            # 3. Industry Fit (look at Gemini 'fits')
            # 3. Industry Fit (look at Gemini 'fits')
            # Check Internship Company first (Priority)
            industry_fit = "Low"
            fits = {}
            
            if person.get('internship_company_info') and 'fits' in person['internship_company_info']:
                fits = person['internship_company_info']['fits']
            elif person.get('current_company_info') and 'fits' in person['current_company_info']:
                fits = person['current_company_info']['fits']
                
            if fits:
                 # Simplified for SWE-only pivot
                 industry_fit = fits.get('Tech', "Unknown")
            
            person['Industry Fit'] = industry_fit
            
            # 4. Role Fit (Infer from Heuristic Role Score)
            role_fit = "Low"
            details = person.get('score_details', {})
            # Max role score is 20 for SWE in internship, 15 current
            role_score = details.get('internship_role_score', 0)
            
            if role_score >= 15: role_fit = "High"
            elif role_score >= 8: role_fit = "Medium"
            
            person['Industry Fit'] = industry_fit
            
            # 4. Role Fit (Infer from Heuristic Role Score)
            role_fit = "Low"
            details = person.get('score_details', {})
            # Max role score is 40 for specialist, 20 for SWE
            # If specialist (Max 40): >30 High, >15 Med
            # If SWE (Max 20): >15 High, >8 Med
            role_score = details.get('internship_role_score', 0)

            
            person['Role Fit'] = role_fit

        # Create DataFrame with results
        results_df = pd.DataFrame(high_confidence)
        
        # Select relevant columns
        output_columns = [
            'Name', 'Email', 'Cohort', 'Match Score', 'Category', 
            'Role Fit', 'Industry Fit',
            'Cansbridge Internship Company', 
            'Current Position', 'Current Company', 'LinkedIn Profile',
            'cohort_year', 'stayed_at_internship',
            'llm_confidence', 'llm_reasoning', 'achievement',
            'email_subject', 'email_body'
        ]
        
        # Only include columns that exist
        output_columns = [col for col in output_columns if col in results_df.columns]
        results_df = results_df[output_columns]
        
        results_df.to_csv(output_path, index=False)
        
        # Complete
        processing_state['stage'] = 'complete'
        processing_state['progress'] = 100
        processing_state['message'] = f'Complete! Found {len(high_confidence)} alumni to reach out to.'
        processing_state['results'] = {
            'filename': output_filename,
            'count': len(high_confidence),
            'alumni': high_confidence[:20]  # Send first 20 for preview
        }
        
        return jsonify({
            'success': True,
            'results': processing_state['results'],
            'stats': {
                'total_loaded': stats['total_records'],
                'after_heuristic': len(filtered_alumni),
                'after_llm': len(high_confidence),
                'faang_count': sum(1 for p in high_confidence if p.get('is_faang')),
                'startup_count': sum(1 for p in high_confidence if p.get('is_startup'))
            }
        })
        
    except Exception as e:
        processing_state['stage'] = 'error'
        processing_state['message'] = str(e)
        return jsonify({'error': str(e)}), 500


@app.route('/api/progress')
def get_progress():
    """Get current processing progress."""
    return jsonify(processing_state)


@app.route('/api/download/<filename>')
def download_results(filename):
    """Download results CSV."""
    filepath = os.path.join(app.config['RESULTS_FOLDER'], secure_filename(filename))
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    return jsonify({'error': 'File not found'}), 404


@app.route('/api/fields')
def get_available_fields():
    """Get available career fields."""
    heuristic = HeuristicFilter()
    return jsonify({'fields': heuristic.get_available_fields()})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
