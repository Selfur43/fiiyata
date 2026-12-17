"""Conservative MSG/EML quote intake: text evidence, not guessed commercial fields."""
from email import policy
from email.parser import BytesParser
import re

def extract_email(blob,filename):
    if filename.lower().endswith('.msg'):
        try:
            import extract_msg
        except ImportError as exc:raise RuntimeError('Install extract-msg for .msg support') from exc
        import tempfile,os
        with tempfile.NamedTemporaryFile(suffix='.msg',delete=False) as f:f.write(blob);path=f.name
        try:
            msg=extract_msg.Message(path)
            body=msg.body or '';subject=msg.subject or '';sender=msg.sender or '';date=str(msg.date or '')
            msg.close()
        finally:os.unlink(path)
    else:
        message=BytesParser(policy=policy.default).parsebytes(blob)
        subject=str(message.get('subject',''));sender=str(message.get('from',''));date=str(message.get('date',''))
        part=message.get_body(preferencelist=('plain',))
        body=part.get_content() if part else ''
    return {'source':filename,'subject':subject,'sender':sender,'record_date':date,'body':body}

def quote_candidates(email):
    # Extract only explicit candidates; never assign a material without confirmation.
    pattern=r'(?<!\w)(\d[\d.,]*)\s*(EUR|USD|TRY|€|\$)(?!\w)'
    out=[]
    for m in re.finditer(pattern,email.get('body',''),re.I):
        curr={'€':'EUR','$':'USD'}.get(m.group(2).upper(),m.group(2).upper())
        out.append({'kind':'QUOTE_CANDIDATE','material_no':'','material_name':'','supplier':email.get('sender',''),
                    'price_raw':m.group(1),'currency':curr,'record_date':email.get('record_date',''),
                    'source':email['source'],'origin':'MSG/EML','location':f'body:{m.start()}',
                    'status':'REVIEW_IDENTITY_AND_PRICE','description':email.get('subject','')})
    return out
