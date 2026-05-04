#!/opt/hermes-daily-digest/venv/bin/python
import os
import sys
import datetime
import feedparser
import requests
from bs4 import BeautifulSoup
import pandas as pd
import matplotlib.pyplot as plt
import io
import base64
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from dotenv import load_dotenv
from uuid import uuid4

# Load environment variables
load_dotenv('/opt/hermes-daily-digest/.env')

# News feed sources (reduced: no local/state and no oil news)
NEWS_FEEDS = {
    'World News': [
        'https://feeds.bbci.co.uk/news/world/rss.xml',
        'https://feeds.reuters.com/reuters/worldnews',
    ],
    'Automobiles/GM/Chevy': [
        'https://gmauthority.com/blog/feed/',
        'https://feeds.feedburner.com/GMInsideNews',
    ],
    'Cannabis/Hemp': [
        'https://www.marijuanamoment.net/feed/',
        'https://norml.org/news/feed',
    ],
}

class DailyDigest:
    def __init__(self):
        self.sender_email = os.getenv('EMAIL_USERNAME')
        self.sender_password = os.getenv('EMAIL_PASSWORD')
        self.recipient_email = os.getenv('RECIPIENT_EMAIL')
        self.smtp_host = os.getenv('SMTP_HOST', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.date = datetime.datetime.now().strftime('%Y-%m-%d')
        self.dry_run = os.getenv('DRY_RUN', '0') in ('1', 'true', 'yes')
        self.images = []  # Store image data for attachments
        
    def fetch_news(self):
        """Fetch news from RSS feeds (limit to 2 articles per feed)"""
        news_data = {}
        for category, feeds in NEWS_FEEDS.items():
            news_data[category] = []
            for feed_url in feeds:
                try:
                    feed = feedparser.parse(feed_url)
                    for entry in getattr(feed, 'entries', [])[:2]:  # Top 2 stories per feed
                        news_data[category].append({
                            'title': entry.get('title', 'No title'),
                            'link': entry.get('link', ''),
                            'summary': (entry.get('summary', '')[:140] + '...') if entry.get('summary') else 'No summary'
                        })
                except Exception as e:
                    print(f"Error fetching {feed_url}: {e}")
        return news_data
    
    def create_portfolio_chart(self):
        """Create a sample portfolio performance chart"""
        dates = pd.date_range(end=datetime.datetime.now(), periods=30)
        values = [1000 + i*7 + (i%5)*15 for i in range(30)]
        
        plt.figure(figsize=(8, 4))
        plt.plot(dates, values, color='#3498db', linewidth=2)
        plt.title('Portfolio Performance (Last 30 Days)', fontsize=14, color='#2c3e50')
        plt.xlabel('Date', fontsize=10)
        plt.ylabel('Value ($)', fontsize=10)
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45, fontsize=8)
        plt.tight_layout()
        
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        chart_data = buffer.getvalue()
        plt.close()
        
        # Store for attachment
        cid = f"portfolio_chart_{uuid4()}@hermes.local"
        self.images.append({'cid': cid, 'data': chart_data, 'filename': 'portfolio.png'})
        return f"cid:{cid}"
    
    def create_category_distribution_chart(self, news_data):
        """Create a small bar chart showing article counts per category"""
        categories = [cat for cat in news_data.keys() if news_data[cat]]
        counts = [len(news_data[cat]) for cat in categories]
        if not categories:
            return ''
        plt.figure(figsize=(6, 2.5))
        colors = ['#3498db', '#e67e22', '#2ecc71']
        plt.barh(range(len(categories)), counts, color=colors[:len(categories)])
        plt.yticks(range(len(categories)), categories, fontsize=9)
        plt.xlabel('Articles', fontsize=9)
        plt.title('Articles per Category', fontsize=10)
        plt.tight_layout()
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        chart_data = buffer.getvalue()
        plt.close()
        
        cid = f"category_chart_{uuid4()}@hermes.local"
        self.images.append({'cid': cid, 'data': chart_data, 'filename': 'categories.png'})
        return f"cid:{cid}"
    
    def create_category_badge(self, category, color):
        """Create a simple SVG badge for a category"""
        # Create SVG badge
        svg = f"""<svg width="200" height="60" xmlns="http://www.w3.org/2000/svg">
  <rect width="200" height="60" fill="{color}" rx="8"/>
  <text x="100" y="35" text-anchor="middle" fill="white" font-family="Arial" font-size="14">{category}</text>
</svg>"""
        
        img_buffer = io.BytesIO()
        
        # Try to convert SVG to PNG using cairosvg if available
        try:
            import cairosvg
            cairosvg.svg2png(bytestring=svg.encode('utf-8'), write_to=img_buffer)
            img_buffer.seek(0)
        except ImportError:
            # Fallback: return the SVG directly as data URI for compatibility
            svg_base64 = base64.b64encode(svg.encode('utf-8')).decode()
            # SVG data URIs are more likely to work than PNG conversion
            return f"data:image/svg+xml;base64,{svg_base64}"
        
        cid = f"badge_{category.replace(' ', '_').replace('/', '_')}_{uuid4()}@hermes.local"
        self.images.append({'cid': cid, 'data': img_buffer.getvalue(), 'filename': f'{category}_badge.png'})
        return f"cid:{cid}"
    
    def build_html_email(self, news_data, portfolio_chart_cid, category_chart_cid):
        """Build the HTML email with diverse layout"""
        
        # Create category badges
        badges_html = '<div style="display: flex; gap: 10px; margin: 20px 0; flex-wrap: wrap;">'
        color_map = {
            'World News': '#1e90ff',
            'Automobiles/GM/Chevy': '#ff7f0e',
            'Cannabis/Hemp': '#2ca02c',
        }
        
        for category in news_data.keys():
            if category in color_map:
                badge_cid = self.create_category_badge(category, color_map[category])
                # Use data URI for badges since they're simple SVGs and more likely to work
                badges_html += f'<div style="flex: 1; text-align: center; min-width: 150px; max-width: 200px;"><img src="{badge_cid}" alt="{category}" style="width: 100%; height: auto; border-radius: 6px;"></div>'
        badges_html += '</div>'
        
        html_content = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>Daily Digest - {self.date}</title>
  <style>
    body {{ font-family: Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 0; }}
    .wrap {{ max-width: 800px; margin: 0 auto; padding: 20px; }}
    .header {{ text-align: center; padding: 20px; background: #2c3e50; color: white; border-radius: 8px 8px 0 0; }}
    .title {{ font-size: 24px; margin: 0; }}
    .date {{ font-size: 14px; opacity: 0.9; }}
    .charts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin: 20px 0; }}
    .chart {{ background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); text-align: center; }}
    .chart img {{ max-width: 100%%; height: auto; }}
    .section {{ background: white; margin: 20px 0; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
    .section-title {{ font-size: 18px; color: #2c3e50; margin-bottom: 15px; padding-bottom: 10px; border-bottom: 2px solid #3498db; }}
    .article {{ margin-bottom: 15px; padding-bottom: 15px; border-bottom: 1px solid #ecf0f1; }}
    .article:last-child {{ border-bottom: none; margin-bottom: 0; padding-bottom: 0; }}
    .article h3 {{ margin: 0 0 8px 0; font-size: 16px; }}
    .article h3 a {{ color: #3498db; text-decoration: none; }}
    .article h3 a:hover {{ text-decoration: underline; }}
    .article p {{ margin: 0; font-size: 14px; color: #7f8c8d; line-height: 1.5; }}
    .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #95a5a6; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="header">
      <div class="title">Daily News Digest</div>
      <div class="date">{self.date}</div>
    </div>
    
    {badges_html}
    
    <div class="charts">
      <div class="chart">
        <h4 style="margin-top: 0;">Portfolio Performance</h4>
        <img src="{portfolio_chart_cid}" alt="Portfolio Chart">
      </div>
      <div class="chart">
        <h4 style="margin-top: 0;">Articles by Category</h4>
        <img src="{category_chart_cid}" alt="Category Chart">
      </div>
    </div>
    
    """ + """""".join(self._build_section(category, articles) for category, articles in news_data.items() if articles) + """"""
    
    <div class="footer">
      Daily Digest | Generated at """ + datetime.datetime.now().strftime('%H:%M:%S %Z') + """<br>
      Sources: BBC World, Reuters World, GM News, Marijuana Moment, NORML
    </div>
  </div>
</body>
</html>"""
        
        return html_content
    
    def _build_section(self, category, articles):
        """Build HTML section for a news category"""
        if not articles:
            return ''
        section_html = f""""""
    <div class="section">
      <h2 class="section-title">{category}</h2>
"""
        for article in articles[:3]:
            section_html += f""""""
      <div class="article">
        <h3><a href="{article['link']}">{article['title']}</a></h3>
        <p>{article['summary']}</p>
      </div>
"""
        section_html += "    </div>"
        return section_html
    
    def send_email(self, html_content):
        """Send the HTML email with image attachments"""
        try:
            if self.dry_run:
                print('[DRY-RUN] Would send email to', self.recipient_email)
                print('[DRY-RUN] HTML content length:', len(html_content))
                return True
                
            msg = MIMEMultipart('related')
            msg['Subject'] = f"Daily Digest - {self.date}"
            msg['From'] = self.sender_email
            msg['To'] = self.recipient_email
            
            # Attach HTML content
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            # Attach all images
            for img in self.images:
                image_part = MIMEImage(img['data'])
                image_part.add_header('Content-ID', f"<{img['cid']}>")
                image_part.add_header('Content-Disposition', 'inline', filename=img['filename'])
                msg.attach(image_part)
            
            # Send via SMTP
            import smtplib
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls()
            server.login(self.sender_email, self.sender_password)
            server.send_message(msg)
            server.quit()
            
            print(f"Email sent successfully to {self.recipient_email}")
            return True
        except Exception as e:
            print(f"Failed to send email: {e}")
            return False
    
    def run(self):
        """Main execution"""
        print("Starting daily digest generation...")
        
        # Fetch news
        news_data = self.fetch_news()
        total_articles = sum(len(v) for v in news_data.values())
        print(f"Fetched {total_articles} articles across {len(news_data)} categories")
        
        # Create charts and get their CIDs
        portfolio_chart_cid = self.create_portfolio_chart()
        category_chart_cid = self.create_category_distribution_chart(news_data)
        print("Generated charts and prepared image attachments")
        
        # Build HTML email
        html_content = self.build_html_email(news_data, portfolio_chart_cid, category_chart_cid)
        print("Built HTML email content")
        
        # Send email
        success = self.send_email(html_content)
        return success

if __name__ == '__main__':
    digest = DailyDigest()
    sys.exit(0 if digest.run() else 1)
