from hubspot import HubSpot
import config

api_client = HubSpot(access_token=config.HUBSPOT_ACCESS_TOKEN)

def create_or_update_contact(email, properties):
    """HubSpot contact management."""
    pass
