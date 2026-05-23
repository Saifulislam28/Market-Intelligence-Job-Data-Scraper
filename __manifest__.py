{    
    'name':'Market Scout',
    'version':'1.0',
    'summary':'Market Intelligence & Job Data Scraper',
    'description':'Automated tool to scrape and analyze job market trends.',
    'category':'Technical/Intelligence',
    'author':'Saif Ul Islam',
    'depends':['base'],
    'data':[       
        'security/ir.model.access.csv',
        'views/job_source_views.xml',
        'views/market_analysis_views.xml',
        'views/res_users.xml',
        'data/ir_cron_data.xml',
        
    ],
    'installable':True,
    'application':True
}