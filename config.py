import os
from dotenv import load_dotenv

load_dotenv()

TICKETS_COGS = [
    'src.cogs.tickets'  
]

MODERATION_COGS = [
    'src.cogs.moderation' 
]

BOTS_CONFIG = {
    'tickets': {
        'token': os.getenv('TICKETS_TOKEN'),
        'cogs': TICKETS_COGS,
        'prefix': 't!'
    },
    'moderation': {
        'token': os.getenv('MODERATION_TOKEN'),
        'cogs': MODERATION_COGS,
        'prefix': 'm!'
    }
}


TICKET_CHANNEL_SEND_ID = 1466360881892819016     
TICKET_CHANNEL_STAFF_ID = [1466358393626300417]  
TICKET_VOICE_ID = [                              
    1466360489524334779, 
    1466360523753783502, 
    1466360570969329806
]
TICKET_ARCHIVE_ID = 1466398869003829411           

MODERATION_CLEAR_ID = [1466361451911581748, 1466358393626300417, 1466358846657265771]
