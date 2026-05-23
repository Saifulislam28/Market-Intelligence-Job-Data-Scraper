from odoo import fields,models,api
import re
from datetime import datetime, timedelta

class MarketAnalysis(models.Model):
    _name = 'market.scout.analysis'
    _description = 'Market Intelligence Data'
    _order = 'date_found desc'
    
    job_title = fields.Char("Job Title")
    company_name = fields.Char(string="Company")
    location = fields.Char(string="Location")
    
    skill_tags = fields.Text(string="Extracted Skills")
    salary_range = fields.Char(string="Salary Insights")
    
    date_found = fields.Date(string="Date Found",default=fields.Date.context_today)
    source_id = fields.Many2one('market.scout.source',string="Source Site")
    
    priority = fields.Selection([
        
        ('0','Low'),
        ('1','Medium'),
        ('2','High'),
        ('3','Very High'),
    ],string="Priority",default="0")
    
    is_developer_job = fields.Boolean(string="Is Dev Job?",default=False)
    market_score = fields.Integer(string="Market Score",help="Score based on seniority and demand")
    market_status = fields.Char(string="Market Status", compute="_compute_heat")
    saturation_index = fields.Float(string="City Heat %", compute="_compute_heat")
    match_percentage = fields.Float(string="Your Match %", compute="_compute_cv_match", store=False)
    salary_projection = fields.Char(string="Salary Projection", compute="_compute_salary_projection", store=True)
    is_projected = fields.Boolean(string="Is Projected?", default=False)
    active = fields.Boolean(default=True)
    
    @api.depends('location','date_found')
    def _compute_heat(self):
        for record in self:
            if record.location and record.date_found:
                city_jobs_count = self.env['market.scout.analysis'].search_count([
                    ('location', '=', record.location),
                    ('date_found', '=', fields.Date.today()),
                ])
                calculation = (city_jobs_count / 10.0) * 100
                record.saturation_index = min(calculation, 100.0)
                
                if city_jobs_count >= 10:
                    record.market_status = "🔥 HOT MARKET"
                elif city_jobs_count >= 5:
                    record.market_status = "⚡ Trending"
                else:
                    record.market_status = "Stable"
            else:
                record.saturation_index =  0.0
                record.market_status = "No Data"
            
    def get_skill_stats(self):
        all_records = self.search([])
        skill_map = {}
        
        for rec in all_records:
            if rec.skill_tags:
                skills = [s.strip() for s in rec.skill_tags.split(',')]
                for s in skills:
                    skill_map[s] = skill_map.get(s, 0) + 1
        print("SKILL TRENDS:", skill_map)
        return skill_map
    
    def generate_market_intelligence_report(self):
        all_data = self.search([])
        if not all_data:
            return "No data found to analyze!"
        
        report = {
            'total_jobs': len(all_data),
            'top_skills': {},
            'city_distribution': {},
            'avg_market_score': 0,
            'developer_vs_others': {'dev': 0, 'non_dev': 0},
            'salary_hotspots': []
        }
        
        total_score = 0
        for rec in all_data:
            if rec.skill_tags:
                skills = [s.strip().upper() for s in rec.skill_tags.split(',')]
                for s in skills:
                    report['top_skills'][s] = report['top_skills'].get(s, 0) + 1
                    
            city = rec.location or 'Unknown'
            report['city_distribution'][city] = report['city_distribution'].get(city, 0) + 1
            
            if rec.is_developer_job:
                report['developer_vs_others']['dev'] += 1
            else:
                report['developer_vs_others']['non_dev'] += 1
            
            total_score += rec.market_score
            if rec.market_score >= 9 and rec.is_developer_job:
                report['salary_hotspots'].append({
                    'company': rec.company_name,
                    'city': rec.location,
                    'title': rec.job_title
                })
        report['avg_market_score'] = total_score / len(all_data)
        sorted_skills = sorted(report['top_skills'].items(), key=lambda x: x[1], reverse=True)
        report['top_skills'] = sorted_skills[:5] # Top 5 Skills
        print("="*40)
        print("🚀 MARKET INTELLIGENCE SUMMARY")
        print(f"Total Jobs Analyzed: {report['total_jobs']}")
        print(f"Average Market Score: {report['avg_market_score']:.2f}")
        print(f"🔥 TOP SKILLS IN DEMAND: {report['top_skills']}")
        print(f"📍 CITY WISE JOBS: {report['city_distribution']}")
        print(f"💼 HIGH PAYING OPPORTUNITIES: {len(report['salary_hotspots'])}")
        print("="*40)
        return report
    
    
    @api.depends('skill_tags')
    def _compute_cv_match(self):
        user_skills_raw = self.env.user.employee_skills or ""
        my_skills = [s.strip().upper() for s in user_skills_raw.split(',') if s.strip()]
        print(f"DEBUG: My Skills found in Profile -> {my_skills}") # Terminal mein check karein
        
        for record in self:
            if not record.skill_tags or not my_skills:
                record.match_percentage = 0.0
                continue
            
            job_skills = [s.strip().upper() for s in record.skill_tags.split(',')]
            matched_skills = [skill for skill in job_skills if skill in my_skills]
            print(f"DEBUG: Job -> {record.job_title} | Matched -> {matched_skills}")
            
            if job_skills:
                match_val = (len(matched_skills) / len(job_skills)) * 100
                record.match_percentage = min(match_val, 100)
            else:
                record.match_percentage = 0.0
                
    
    @api.depends('salary_range','job_title','location')
    def _compute_salary_projection(self):
        for record in self:
            if record.salary_range and any(char.isdigit() for char in record.salary_range):
                record.salary_projection = record.salary_range
                record.is_projected = False
                continue
            
        domain = [
            
            ('job_title', '=ilike', record.job_title),
            ('location','=ilike',record.location),
            ('salary_range', '!=', 'Not Disclosed'),
            ('id', '!=', record.id)
        ]
        
        similar_jobs = self.search(domain)
        
        if similar_jobs:
            salaries = []
            for job in similar_jobs:
                nums = re.findall(r'\d+', job.salary_range.replace(',', ''))
                if nums:
                    val = int(nums[0])
                    
                    if 'k' in job.salary_range.lower():
                        val *= 1000
                    salaries.append(val)
            
            if salaries:
                avg_salary = sum(salaries) / len(salaries)
                record.salary_projection = f"Est. {avg_salary/1000:.1f}k (Market Avg)"
                record.is_projected = True
            else:
                record.salary_projection = "Market Data Insufficient"
        else:
            record.salary_projection = "No Comparison Found"
        
    
    @api.model
    def action_archive_expired_jobs(self):
        expiry_date = datetime.now() - timedelta(days=30)
        
        expired_jobs = self.search([
            
            ('date_found','<',expiry_date),
            ('active', '=',True)
        ])
        
        if expired_jobs:
            expired_jobs.write({'active':False})
            print(f"🧹 DEBUG: {len(expired_jobs)} jobs archived successfully.")
        return True
    
    @api.model
    def _setup_archive_cron(self):
        """Ye function manually cron create karega baghair XML error ke"""
        cron_exists = self.env['ir.cron'].search([('name', '=', 'Market Scout: Auto Archive')], limit=1)
        if not cron_exists:
            self.env['ir.cron'].create({
                'name': 'Market Scout: Auto Archive',
                'model_id': self.env.ref('market_scout.model_market_scout_analysis').id,
                'state': 'code',
                'code': 'model.action_archive_expired_jobs()',
                'interval_number': 1,
                'interval_type': 'days',
                'numbercall': -1,
                'active': True,
            })