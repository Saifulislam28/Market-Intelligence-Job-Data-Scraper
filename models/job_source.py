from odoo import models,fields,api,_
from odoo.exceptions import UserError,ValidationError
import requests
from bs4 import BeautifulSoup
import re

class JobSource(models.Model):
    _name = 'market.scout.source'
    _description = 'Job Market Source'
    
    name = fields.Char(string="Source Name",required=True,help="e.g. LinkedIn, Indeed")
    source_url = fields.Char(string="Target URL",required=True)
    state = fields.Selection([
        
        ('draft','Draft'),
        ('active','Active'),
        ('error','Scraping Error')        
    ])
    
    last_scraped = fields.Datetime(string="Last Scraped At")
    data_count = fields.Integer(string="Record Count",compute="_compute_data_count")
    best_job = fields.Char(string="Top Opportunity Today", compute="_compute_best_job", store=False)
    
            
    def action_fetch_data(self):
        for record in self:
            if not record.source_url:
                raise UserError(_("Please provide a URL first!"))
            
            try:
                header = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
                response = requests.get(record.source_url,headers=header,timeout=10)
                
                
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    job_cards = soup.find_all('div', class_='card-content')
                    
                    for card in job_cards:
                        title = card.find('h2',class_="title").get_text().strip()
                        company = card.find('h3',class_="company").get_text().strip()
                        location = card.find('p',class_="location").get_text().strip()
                        extracted_skills = self._extract_skills(title)
                        
                        if "Senior" in title:
                            test_title = title + " 150K"
                        else:
                            test_title = title
                        salary = self._guess_salary(test_title)       

                        print(f"DEBUG: Searching for {title} at {company} for source {record.id}")
                                                
                        existing_job = self.env['market.scout.analysis'].search([
                            ('job_title','=ilike',title),
                            ('company_name', '=ilike',company),
                            ('source_id', '=', record.id)
                        ],limit=1)
                        
                        if existing_job:
                            existing_job.write({
                                
                            'date_found':fields.Date.today(),
                            'skill_tags': extracted_skills,
                            'salary_range': salary,
                            
                            })
                        else:
                            priority, score, is_dev = self._apply_intelligence(title)                            
                            self.env['market.scout.analysis'].create({
                                'job_title':title,
                                'company_name': company,
                                'location':location,
                                'source_id':record.id,
                                'priority':priority,
                                'market_score':score,
                                'is_developer_job':is_dev,
                                'skill_tags': extracted_skills,
                                'salary_range':salary,
                                'date_found':fields.Date.today(),
                            })
                    
                    record.state = 'active'
                    record.last_scraped = fields.Datetime.now()
                else:
                    record.state = 'error'
            
            except Exception as e:
                record.state = 'error'
                raise UserError(_("Connection Error: %s") % str(e))
        
    @api.depends('source_url')
    def _compute_data_count(self):
        for record in self:
            count = self.env['market.scout.analysis'].search_count([
                
                ('source_id','=',record.id)
            ])
            record.data_count = count
    
    def _apply_intelligence(self,title):
        score = 0
        priority = '0'
        is_dev = False
        
        title_lower = title.lower()
        
        if any(word in title_lower for word in ['senior', 'lead', 'manager', 'architect']):
            priority = '3'
            score += 50
        elif 'junior' in title_lower or 'intern' in title_lower:
            priority = '1'
            score += 10
        else:
            priority = '2'
            score += 30
        
        tech_keywords = ['python','odoo','django','react','javascript', 'developer', 'engineer']
        if any(tech in title_lower for tech in tech_keywords):
            is_dev = True
            score += 20
            
        return priority,score,is_dev
        
    
    def _extract_skills(self, text):
        skills_list = ['python', 'odoo', 'django', 'react', 'javascript', 'sql', 'api', 'docker', 'aws']
        found_skills = [skill.capitalize() for skill in skills_list if skill in text.lower()]
        return ", ".join(found_skills)
      
  
    def _guess_salary(self, text):
        salary_found = re.findall(r'\d+k|\d+,\d+', text.lower())
        if salary_found:
            print(f"✅ DEBUG: Salary Found -> {salary_found[0]}") # Terminal mein nazar ayega
            return f"Estimated: {salary_found[0]}"
        return "Not Disclosed"
    
    def _compute_best_job(self):
        for record in self:
            top_job = self.env['market.scout.analysis'].search([
                ('source_id', '=', record.id),
                ('date_found', '=', fields.Date.today()),
                ], order='market_score desc', limit=1)
            
            if top_job:
                record.best_job = f"🔥 {top_job.job_title} @ {top_job.company_name} [Score: {top_job.market_score}]"
            else:
                record.best_job = "No new jobs today"