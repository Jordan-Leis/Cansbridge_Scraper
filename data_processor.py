"""
Data loading, cleaning, and deduplication for alumni records.
"""
import pandas as pd
from typing import List, Dict
import re


class DataProcessor:
    """Handles loading and cleaning alumni CSV data."""
    
    def __init__(self, csv_paths: List[str]):
        """Initialize with paths to CSV files."""
        self.csv_paths = csv_paths
        self.data = None
        
    def load_and_deduplicate(self) -> pd.DataFrame:
        """Load CSVs and remove duplicates."""
        # Load all CSV files
        dfs = []
        errors = []
        
        for path in self.csv_paths:
            try:
                # Check if file has content
                import os
                if not os.path.exists(path):
                    errors.append(f"{os.path.basename(path)}: File not found")
                    continue
                    
                if os.path.getsize(path) == 0:
                    print(f"Skipping empty file: {path}")
                    errors.append(f"{os.path.basename(path)}: Empty file")
                    continue
                    
                # Try reading with different encodings and engines
                try:
                    # First try default engine (c-engine) with utf-8-sig
                    df = pd.read_csv(path, encoding='utf-8-sig')
                except:
                    try:
                        # Try latin-1
                        df = pd.read_csv(path, encoding='latin-1')
                    except:
                        # Try python engine which is more robust for some dirty files
                        df = pd.read_csv(path, engine='python')
                
                # Check if dataframe is empty
                if df.empty:
                    print(f"Skipping empty dataframe: {path}")
                    errors.append(f"{os.path.basename(path)}: Empty DataFrame")
                    continue

                # Clean column names (strip whitespace)
                df.columns = df.columns.str.strip()
                
                # Check for required columns
                required_cols = ['Cohort', 'Name', 'Email']
                missing = [col for col in required_cols if col not in df.columns]
                
                if missing:
                    print(f"File {os.path.basename(path)} is missing columns: {missing}")
                    
                    # Try to map case-insensitive or close matches
                    col_map = {col.lower().strip(): col for col in df.columns}
                    rename_map = {}
                    
                    for req in missing:
                        if req.lower() in col_map:
                            rename_map[col_map[req.lower()]] = req
                    
                    if rename_map:
                        print(f"Found matches, renaming: {rename_map}")
                        df = df.rename(columns=rename_map)
                        missing = [col for col in required_cols if col not in df.columns]
                    
                    if missing:
                        msg = f"Skipping {os.path.basename(path)} - missing required columns: {missing}. Found: {df.columns.tolist()}"
                        print(msg)
                        errors.append(msg)
                        continue
                    
                dfs.append(df)
            except Exception as e:
                msg = f"Error reading {path}: {str(e)}"
                print(msg)
                errors.append(msg)
                continue
        
        if not dfs:
            error_msg = "; ".join(errors) if errors else "Unknown error"
            raise ValueError(f"No valid data found in uploaded CSV files. details: {error_msg}")
            
        # Combine all dataframes
        combined = pd.concat(dfs, ignore_index=True)
        
        # Remove exact duplicates
        combined = combined.drop_duplicates()
        
        # Remove duplicates by email (keep first occurrence)
        combined = combined.drop_duplicates(subset=['Email'], keep='first')
        
        # Clean the data
        combined = self._clean_data(combined)
        
        self.data = combined
        return combined
    
    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and standardize data."""
        # Convert to string and handle NaN
        df = df.fillna('')
        
        # Clean email addresses
        df['Email'] = df['Email'].str.lower().str.strip()
        
        # Clean LinkedIn URLs
        df['LinkedIn Profile'] = df['LinkedIn Profile'].apply(self._clean_linkedin_url)
        
        # Remove rows with no email and no name
        df = df[~((df['Email'] == '') & (df['Name'] == ''))]
        
        # Extract cohort year
        df['cohort_year'] = df['Cohort'].apply(self._extract_cohort_year)
        df['years_since_cohort'] = df['cohort_year'].apply(
            lambda y: 2026 - y if y and y > 0 else 999
        )
        
        # Check if they stayed at internship company
        df['stayed_at_internship'] = df.apply(self._check_stayed_at_internship, axis=1)
        
        # Add a combined background field for easier searching
        df['Full_Background'] = (
            df['Current Position'].fillna('') + ' ' +
            df['Current Company'].fillna('') + ' ' +
            df['Past Jobs (Position @ Company)'].fillna('') + ' ' +
            df['Degree(s)'].fillna('')
        ).str.lower()
        
        return df
    
    def _clean_linkedin_url(self, url: str) -> str:
        """Standardize LinkedIn URLs."""
        if pd.isna(url) or url == '':
            return ''
        
        url = str(url).strip()
        
        # Extract just the profile part
        match = re.search(r'linkedin\.com/in/([^/\s?]+)', url)
        if match:
            return f"https://www.linkedin.com/in/{match.group(1)}/"
        
        return url
    
    def _extract_cohort_year(self, cohort: str) -> int:
        """Extract year from cohort field."""
        if not cohort or cohort == '':
            return None
        
        # Try to find 4-digit year
        import re
        match = re.search(r'(20\d{2})', str(cohort))
        if match:
            return int(match.group(1))
        
        # If just a number like "2024" or "24"
        try:
            year = int(cohort)
            if year < 100:  # Handle 2-digit years
                year = 2000 + year
            if 2010 <= year <= 2030:
                return year
        except:
            pass
        
        return None
    
    def _check_stayed_at_internship(self, row) -> bool:
        """Check if fellow stayed at their internship company (full-time)."""
        internship_company = str(row.get('Cansbridge Internship Company', '')).lower().strip()
        current_company = str(row.get('Current Company', '')).lower().strip()
        
        if not internship_company or not current_company:
            return False
        
        # Simple check: if current company contains internship company name
        # (handles variations like "Google" vs "Google Cloud")
        return internship_company in current_company or current_company in internship_company
    
    def get_stats(self) -> Dict[str, int]:
        """Get statistics about the loaded data."""
        if self.data is None:
            return {}
        
        return {
            'total_records': len(self.data),
            'with_email': len(self.data[self.data['Email'] != '']),
            'with_linkedin': len(self.data[self.data['LinkedIn Profile'] != '']),
            'with_current_position': len(self.data[self.data['Current Position'] != ''])
        }
    
    def export_to_dict(self) -> List[Dict]:
        """Export cleaned data as list of dictionaries."""
        if self.data is None:
            return []
        
        return self.data.to_dict('records')
