"""
Helper functions for web application.
"""

import csv
from io import StringIO
from flask import make_response


def generate_csv_response(data, filename, headers):
    """
    Generate CSV file response.
    
    Args:
        data: List of dictionaries or tuples
        filename: Download filename
        headers: List of column headers
        
    Returns:
        Flask response with CSV file
    """
    si = StringIO()
    writer = csv.writer(si)
    
    # Write headers
    writer.writerow(headers)
    
    # Write data
    for row in data:
        if isinstance(row, dict):
            writer.writerow([row.get(h, '') for h in headers])
        else:
            writer.writerow(row)
    
    # Create response
    output = make_response(si.getvalue())
    output.headers['Content-Disposition'] = f'attachment; filename={filename}'
    output.headers['Content-type'] = 'text/csv'
    
    return output


def get_current_user(db_manager):
    """
    Get current logged-in user from session.
    
    Args:
        db_manager: Database manager instance
        
    Returns:
        User object or None
    """
    from flask import session
    from database.models import User
    
    user_id = session.get('user_id')
    if not user_id:
        return None
    
    with db_manager.session_scope() as db_session:
        return db_session.query(User).filter_by(id=user_id).first()