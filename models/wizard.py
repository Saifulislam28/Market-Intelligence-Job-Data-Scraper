from odoo import models, fields, api

class MarketIntelligenceWizard(models.TransientModel):
    _name = 'market.intelligence.wizard'
    _description = 'Market Report Wizard'

    total_jobs = fields.Integer("Total Jobs Analyzed", readonly=True)
    avg_score = fields.Float("Average Market Score", readonly=True)
    top_skills = fields.Text("Top Skills in Demand", readonly=True)
    hot_spots = fields.Text("High Paying Opportunities", readonly=True)

    @api.model
    def default_get(self, fields_list):
        """Ye method wizard khulne se pehle data load kar dega"""
        res = super(MarketIntelligenceWizard, self).default_get(fields_list)
        
        analysis_obj = self.env['market.scout.analysis']
        report_data = analysis_obj.generate_market_intelligence_report()

        if report_data and isinstance(report_data, dict):
            skills_str = "\n".join([f"🚀 {s[0]}: {s[1]} jobs" for s in report_data.get('top_skills', [])])
            
            hotspots_list = []
            for h in report_data.get('salary_hotspots', []):
                hotspots_list.append(f"💰 {h['title']} @ {h['company']} ({h['city']})")
            hotspots_str = "\n".join(hotspots_list)

            res.update({
                'total_jobs': report_data.get('total_jobs', 0),
                'avg_score': report_data.get('avg_market_score', 0.0),
                'top_skills': skills_str or "No skills data",
                'hot_spots': hotspots_str or "No high paying jobs found",
            })
        
        return res