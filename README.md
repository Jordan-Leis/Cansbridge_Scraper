# Cansbridge Alumni Outreach Tool 🎓

A powerful web application to find and connect with Cansbridge alumni in your target career field. Uses intelligent heuristic filtering + LLM classification to identify the best people to reach out to, then generates personalized cold emails.

## ✨ Features

- **Smart Filtering**: Heuristic keyword matching reduces API costs by 60-75%
- **LLM-Powered Classification**: Gemini AI accurately identifies alumni in your field
- **FAANG & Startup Detection**: Automatically highlights alumni at top companies
- **Personalized Emails**: AI-generated custom outreach messages
- ** Beautiful Web Interface**: Modern, responsive design
- **Free Tier Optimized**: Works with free Gemini API (rate limiting built-in)
- **Generalizable**: Easily configure for SWE, Growth, Agriculture, Product, etc.

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Gemini API key ([Get one free](https://makersuite.google.com/app/apikey))

### Installation

```bash
# 1. Clone or navigate to the project
cd Cansbridge_Scraper

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment variables
cp .env.example .env
# Edit .env with your API key and info

# 4. Run the app
python app.py
```

### Usage

1. **Open your browser** to `http://localhost:5000`

2. **Upload your alumni CSV files** (handles duplicates automatically)

3. **Configure your search**:
   - Enter your Gemini API key
   - Set your name, cohort, and meeting link
   - Choose target field (SWE, Product, Growth, Agriculture)

4. **Adjust settings** (optional):
   - Heuristic threshold (lower = more results, higher cost)
   - LLM confidence threshold (higher = stricter filtering)
   - Max results (limit API usage)

5. **Click "Start Processing"**

6. **Wait for results** (may take several minutes for free tier)

7. **Download your outreach list** as CSV!

## 📊 How It Works

```
CSV Files → Deduplicate → Heuristic Filter → LLM Classification → Email Generation → Results CSV
   240         ~240            ~60-100              ~20-40              ~20-40         Download
```

### Pipeline Stages

1. **Data Processing**: Load CSVs, remove duplicates, clean data
2. **Heuristic Filtering**: Fast keyword matching (positions, companies, degrees)
3. **LLM Classification**: Gemini analyzes each person's background
4. **Email Generation**: AI creates personalized outreach messages

### Special Features

- **FAANG Detection**: Automatically identifies alumni at Google, Meta, Amazon, Apple, Netflix, Microsoft, etc.
- **Startup Identification**: Finds founders and startup employees
- **Achievement Extraction**: AI identifies impressive accomplishments from profiles
- **Rate Limiting**: Respects free tier limits (~15 requests/minute)

## 🎯 Supported Career Fields

- **SWE** (Software Engineering): Developers, ML engineers, data scientists
- **Product**: Product managers, product leads
- **Growth**: Growth marketers, business development
- **Agriculture**: Agtech, sustainable food, farming

Want to add more? Just edit `heuristic_filter.py` and add keywords!

## 📁 Output Format

The CSV includes:

| Column | Description |
|--------|-------------|
| Name | Alumni name |
| Email | Contact email |
| Current Position | Their current role |
| Current Company | Where they work |
| LinkedIn Profile | LinkedIn URL |
| heuristic_score | Keyword match score (0-1) |
| llm_confidence | AI confidence (0-100) |
| llm_reasoning | Why they matched |
| achievement | Cool thing they did |
| is_faang | TRUE if FAANG company |
| is_startup | TRUE if startup |
| email_subject | Generated subject line |
| email_body | Generated email text |

## 💰 Cost Optimization

- **Heuristic filtering first**: Reduces LLM calls by 60-75%
- **Free tier friendly**: ~15 requests/min limit built-in
- **Prioritizes FAANG/startups**: Processes best candidates first
- **Adjustable thresholds**: Control cost vs. coverage

### Estimated Costs (Free Tier)

- 240 alumni → ~60 after heuristics → ~20 final matches
- Total API calls: ~40 (classification + email generation)
- Time: ~3-5 minutes
- Cost: **FREE** ✅

## 🔧 Configuration

### Environment Variables (.env)

```bash
GEMINI_API_KEY=your_api_key_here
YOUR_NAME=Jordan
YOUR_COHORT=2024
MEETING_LINK=https://calendly.com/yourname
```

### Advanced Settings

Edit these in the web UI or pass to the API:

- `heuristic_threshold`: 0.3 (lower = more inclusive)
- `llm_confidence_threshold`: 0.7 (higher = stricter)
- `max_results`: 50 (limit processing)

## 🛠️ Project Structure

```
Cansbridge_Scraper/
├── app.py                 # Flask web application
├── data_processor.py      # CSV loading and deduplication
├── heuristic_filter.py    # Keyword-based filtering
├── llm_classifier.py      # Gemini AI classification
├── email_generator.py     # Personalized email generation
├── templates/
│   └── index.html        # Web interface
├── static/
│   ├── css/style.css     # Modern styling
│   └── js/app.js         # Frontend logic
├── requirements.txt       # Python dependencies
├── .env.example          # Environment template
└── README.md             # This file
```

## 📝 Example Email Output

```
Subject: Cansbridge → Google

Hi Jasmine,

I'm a fellow Cansbridge alum (cohort 2024) and came across your profile. 
I saw you founded an AI startup backed by the Thiel Fellowship - really 
impressive work!

I'm looking to learn more about breaking into the AI/ML space and would 
love to hear about your journey from McGill to founding Readtrellis.

Would you be open to a quick 20-minute coffee chat?

Here's my calendar: https://calendly.com/jordan

Best,
Jordan
```

## 🤝 Sharing This Tool

This tool is **fully generalizable**! Share it with other Cansbridgers:

1. **Fork/clone** this repo
2. **Replace** the CSV files with your own alumni data
3. **Configure** for your target field (edit keywords if needed)
4. **Share** the repo link

They just need to:
- Add their own API key
- Set their name/cohort/meeting link
- Run it!

## ⚠️ Important Notes

### LinkedIn Scraping

**We DON'T scrape LinkedIn** to avoid TOS violations. Instead, we:
- Use existing CSV data (LinkedIn URLs, positions, past jobs)
- Let Gemini AI infer achievements from available data
- Suggest manual enrichment for top prospects

### Privacy

- Emails and API keys are never stored
- Results are saved locally only
- Delete results CSVs when done

### Rate Limits

Free tier Gemini API: ~15 requests/minute
- The tool automatically handles this
- Processing 50 people takes ~3-5 minutes
- Increase `max_results` conservatively

## 🐛 Troubleshooting

**"API key invalid"**: Double-check your Gemini API key at [Google AI Studio](https://makersuite.google.com/app/apikey)

**"Rate limit exceeded"**: Free tier hit, wait 60 seconds and try again

**"No matches found"**: Lower the `heuristic_threshold` or `llm_confidence_threshold`

**"Processing stuck"**: Check browser console for errors, refresh and retry

## 🎓 For Other Career Fields

Want to add a new field? Edit `heuristic_filter.py`:

```python
CAREER_KEYWORDS = {
    "Your_Field": {
        "positions": ["job title 1", "job title 2"],
        "companies": ["company 1", "company 2"],
        "keywords": ["keyword 1", "keyword 2"]
    }
}
```

Then select it in the web UI dropdown!

## 📄 License

MIT License - feel free to modify and share!

## 🙏 Credits

Built for Cansbridge Fellows | Powered by Google Gemini

---

**Happy networking! 🚀**
