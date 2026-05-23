from odoo import fields, models

class ResUsers(models.Model):
    _inherit = 'res.users'
    
    employee_skills = fields.Char(string="My Skills", help="Comma separated skills")