import smtplib
import imaplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.header import decode_header
import ssl
import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import re

class EmailManager:
    def __init__(self, config_file: str = "config/email_config.json"):
        self.config_file = config_file
        self.config = self._load_config()
        self.smtp_connection = None
        self.imap_connection = None
        
    def _load_config(self) -> Dict:
        """Load email configuration"""
        default_config = {
            "smtp": {
                "server": "smtp.gmail.com",
                "port": 587,
                "use_tls": True
            },
            "imap": {
                "server": "imap.gmail.com",
                "port": 993,
                "use_ssl": True
            },
            "accounts": {}
        }
        
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            else:
                # Save default config
                os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
                with open(self.config_file, 'w') as f:
                    json.dump(default_config, f, indent=2)
                return default_config
        except Exception as e:
            print(f"Error loading email config: {e}")
            return default_config
    
    def _save_config(self):
        """Save email configuration"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            print(f"Error saving email config: {e}")
    
    def add_account(self, account_name: str, email_address: str, 
                   password: str, smtp_config: Dict = None, 
                   imap_config: Dict = None) -> Dict:
        """Add an email account"""
        try:
            self.config['accounts'][account_name] = {
                'email': email_address,
                'password': password,
                'smtp': smtp_config or self.config['smtp'].copy(),
                'imap': imap_config or self.config['imap'].copy(),
                'added': datetime.now().isoformat()
            }
            
            self._save_config()
            
            # Test connection
            test_result = self.test_connection(account_name)
            
            return {
                'success': True,
                'account': account_name,
                'email': email_address,
                'test_result': test_result
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def remove_account(self, account_name: str) -> Dict:
        """Remove an email account"""
        if account_name in self.config['accounts']:
            del self.config['accounts'][account_name]
            self._save_config()
            
            return {
                'success': True,
                'account': account_name,
                'message': f"Account {account_name} removed"
            }
        
        return {
            'success': False,
            'error': f"Account {account_name} not found"
        }
    
    def test_connection(self, account_name: str) -> Dict:
        """Test SMTP and IMAP connections"""
        if account_name not in self.config['accounts']:
            return {'error': f"Account {account_name} not found"}
        
        account = self.config['accounts'][account_name]
        results = {}
        
        # Test SMTP
        try:
            if account['smtp']['use_tls']:
                smtp = smtplib.SMTP(account['smtp']['server'], account['smtp']['port'])
                smtp.starttls()
            else:
                smtp = smtplib.SMTP(account['smtp']['server'], account['smtp']['port'])
            
            smtp.login(account['email'], account['password'])
            smtp.quit()
            
            results['smtp'] = {'success': True, 'message': 'SMTP connection successful'}
        except Exception as e:
            results['smtp'] = {'success': False, 'error': str(e)}
        
        # Test IMAP
        try:
            if account['imap']['use_ssl']:
                imap = imaplib.IMAP4_SSL(account['imap']['server'], account['imap']['port'])
            else:
                imap = imaplib.IMAP4(account['imap']['server'], account['imap']['port'])
            
            imap.login(account['email'], account['password'])
            imap.logout()
            
            results['imap'] = {'success': True, 'message': 'IMAP connection successful'}
        except Exception as e:
            results['imap'] = {'success': False, 'error': str(e)}
        
        return results
    
    def connect_smtp(self, account_name: str) -> Dict:
        """Connect to SMTP server"""
        if account_name not in self.config['accounts']:
            return {'error': f"Account {account_name} not found"}
        
        try:
            account = self.config['accounts'][account_name]
            
            if account['smtp']['use_tls']:
                self.smtp_connection = smtplib.SMTP(account['smtp']['server'], 
                                                   account['smtp']['port'])
                self.smtp_connection.starttls()
            else:
                self.smtp_connection = smtplib.SMTP(account['smtp']['server'], 
                                                   account['smtp']['port'])
            
            self.smtp_connection.login(account['email'], account['password'])
            
            return {
                'success': True,
                'message': f"Connected to SMTP server for {account_name}",
                'server': account['smtp']['server']
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def connect_imap(self, account_name: str) -> Dict:
        """Connect to IMAP server"""
        if account_name not in self.config['accounts']:
            return {'error': f"Account {account_name} not found"}
        
        try:
            account = self.config['accounts'][account_name]
            
            if account['imap']['use_ssl']:
                self.imap_connection = imaplib.IMAP4_SSL(account['imap']['server'], 
                                                        account['imap']['port'])
            else:
                self.imap_connection = imaplib.IMAP4(account['imap']['server'], 
                                                    account['imap']['port'])
            
            self.imap_connection.login(account['email'], account['password'])
            
            return {
                'success': True,
                'message': f"Connected to IMAP server for {account_name}",
                'server': account['imap']['server']
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def send_email(self, account_name: str, to: List[str], subject: str,
                  body: str, attachments: List[str] = None, 
                  cc: List[str] = None, bcc: List[str] = None) -> Dict:
        """Send an email"""
        try:
            # Connect if not connected
            if not self.smtp_connection:
                result = self.connect_smtp(account_name)
                if not result.get('success'):
                    return result
            
            account = self.config['accounts'][account_name]
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = account['email']
            msg['To'] = ', '.join(to)
            msg['Subject'] = subject
            
            if cc:
                msg['Cc'] = ', '.join(cc)
            
            # Add body
            msg.attach(MIMEText(body, 'plain'))
            
            # Add attachments
            if attachments:
                for attachment_path in attachments:
                    with open(attachment_path, 'rb') as f:
                        part = MIMEApplication(f.read(), Name=os.path.basename(attachment_path))
                    
                    part['Content-Disposition'] = f'attachment; filename="{os.path.basename(attachment_path)}"'
                    msg.attach(part)
            
            # Send email
            all_recipients = to.copy()
            if cc:
                all_recipients.extend(cc)
            if bcc:
                all_recipients.extend(bcc)
            
            self.smtp_connection.sendmail(account['email'], all_recipients, msg.as_string())
            
            # Log the sent email
            self._log_sent_email(account_name, to, subject, body)
            
            return {
                'success': True,
                'message': f"Email sent successfully to {', '.join(to)}",
                'subject': subject,
                'recipients': {
                    'to': to,
                    'cc': cc or [],
                    'bcc': bcc or []
                },
                'attachments': attachments or [],
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_emails(self, account_name: str, folder: str = 'INBOX', 
                  limit: int = 10, unseen_only: bool = False) -> Dict:
        """Retrieve emails from IMAP server"""
        try:
            # Connect if not connected
            if not self.imap_connection:
                result = self.connect_imap(account_name)
                if not result.get('success'):
                    return result
            
            # Select folder
            self.imap_connection.select(folder)
            
            # Search for emails
            if unseen_only:
                status, data = self.imap_connection.search(None, 'UNSEEN')
            else:
                status, data = self.imap_connection.search(None, 'ALL')
            
            if status != 'OK':
                return {'error': 'Failed to search emails'}
            
            email_ids = data[0].split()
            
            # Get most recent emails
            recent_ids = email_ids[-limit:] if limit else email_ids
            emails = []
            
            for email_id in reversed(recent_ids):  # Most recent first
                status, data = self.imap_connection.fetch(email_id, '(RFC822)')
                
                if status == 'OK':
                    raw_email = data[0][1]
                    email_message = email.message_from_bytes(raw_email)
                    
                    # Parse email
                    parsed_email = self._parse_email(email_message, email_id)
                    emails.append(parsed_email)
            
            return {
                'success': True,
                'account': account_name,
                'folder': folder,
                'total_emails': len(email_ids),
                'retrieved_emails': len(emails),
                'emails': emails,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _parse_email(self, email_message, email_id) -> Dict:
        """Parse email message into structured format"""
        # Decode subject
        subject, encoding = decode_header(email_message['Subject'])[0]
        if isinstance(subject, bytes):
            subject = subject.decode(encoding or 'utf-8')
        
        # Decode sender
        from_header, encoding = decode_header(email_message['From'])[0]
        if isinstance(from_header, bytes):
            from_header = from_header.decode(encoding or 'utf-8')
        
        # Parse sender name and email
        sender_match = re.match(r'(.*?) <(.+?)>', from_header or '')
        if sender_match:
            sender_name = sender_match.group(1).strip()
            sender_email = sender_match.group(2).strip()
        else:
            sender_name = from_header or ''
            sender_email = from_header or ''
        
        # Get date
        date_str = email_message['Date']
        
        # Parse email body
        body = ''
        attachments = []
        
        if email_message.is_multipart():
            for part in email_message.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                
                # Get text body
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    try:
                        body = part.get_payload(decode=True).decode()
                    except:
                        body = part.get_payload(decode=True).decode('latin-1')
                
                # Handle attachments
                elif "attachment" in content_disposition:
                    filename = part.get_filename()
                    if filename:
                        # Decode filename
                        filename, encoding = decode_header(filename)[0]
                        if isinstance(filename, bytes):
                            filename = filename.decode(encoding or 'utf-8')
                        
                        attachments.append({
                            'filename': filename,
                            'size': len(part.get_payload(decode=True)),
                            'content_type': content_type
                        })
        else:
            # Not multipart
            body = email_message.get_payload(decode=True).decode()
        
        return {
            'id': email_id.decode() if isinstance(email_id, bytes) else str(email_id),
            'subject': subject or '(No Subject)',
            'sender': {
                'name': sender_name,
                'email': sender_email
            },
            'to': email_message['To'],
            'date': date_str,
            'body_preview': body[:200] + '...' if len(body) > 200 else body,
            'body_length': len(body),
            'attachments': attachments,
            'read': False  # Would need to check flags
        }
    
    def mark_as_read(self, account_name: str, email_ids: List[str], 
                    folder: str = 'INBOX') -> Dict:
        """Mark emails as read"""
        try:
            if not self.imap_connection:
                result = self.connect_imap(account_name)
                if not result.get('success'):
                    return result
            
            self.imap_connection.select(folder)
            
            for email_id in email_ids:
                self.imap_connection.store(email_id, '+FLAGS', '\\Seen')
            
            return {
                'success': True,
                'message': f"Marked {len(email_ids)} email(s) as read",
                'email_ids': email_ids,
                'folder': folder
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def delete_emails(self, account_name: str, email_ids: List[str], 
                     folder: str = 'INBOX') -> Dict:
        """Delete emails"""
        try:
            if not self.imap_connection:
                result = self.connect_imap(account_name)
                if not result.get('success'):
                    return result
            
            self.imap_connection.select(folder)
            
            for email_id in email_ids:
                self.imap_connection.store(email_id, '+FLAGS', '\\Deleted')
            
            # Expunge to actually delete
            self.imap_connection.expunge()
            
            return {
                'success': True,
                'message': f"Deleted {len(email_ids)} email(s)",
                'email_ids': email_ids,
                'folder': folder
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _log_sent_email(self, account_name: str, to: List[str], 
                       subject: str, body: str):
        """Log sent email for history"""
        log_dir = "data/email_logs"
        os.makedirs(log_dir, exist_ok=True)
        
        log_entry = {
            'account': account_name,
            'to': to,
            'subject': subject,
            'body_preview': body[:500],
            'timestamp': datetime.now().isoformat()
        }
        
        log_file = os.path.join(log_dir, f"sent_{datetime.now().strftime('%Y-%m')}.jsonl")
        
        try:
            with open(log_file, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            print(f"Error logging email: {e}")
    
    def get_email_folders(self, account_name: str) -> Dict:
        """Get list of email folders"""
        try:
            if not self.imap_connection:
                result = self.connect_imap(account_name)
                if not result.get('success'):
                    return result
            
            status, folders = self.imap_connection.list()
            
            if status != 'OK':
                return {'error': 'Failed to get folders'}
            
            parsed_folders = []
            for folder in folders:
                if isinstance(folder, bytes):
                    folder = folder.decode()
                
                # Parse folder name from IMAP response
                parts = folder.split(' "/" ')
                if len(parts) > 1:
                    folder_name = parts[1].strip('"')
                    parsed_folders.append(folder_name)
            
            return {
                'success': True,
                'account': account_name,
                'folders': parsed_folders,
                'count': len(parsed_folders)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def search_emails(self, account_name: str, search_criteria: Dict,
                     folder: str = 'INBOX', limit: int = 20) -> Dict:
        """Search emails with various criteria"""
        try:
            if not self.imap_connection:
                result = self.connect_imap(account_name)
                if not result.get('success'):
                    return result
            
            self.imap_connection.select(folder)
            
            # Build IMAP search query
            search_parts = []
            
            if 'subject' in search_criteria:
                search_parts.append(f'SUBJECT "{search_criteria["subject"]}"')
            
            if 'from' in search_criteria:
                search_parts.append(f'FROM "{search_criteria["from"]}"')
            
            if 'to' in search_criteria:
                search_parts.append(f'TO "{search_criteria["to"]}"')
            
            if 'body' in search_criteria:
                search_parts.append(f'BODY "{search_criteria["body"]}"')
            
            if 'since' in search_criteria:
                search_parts.append(f'SINCE {search_criteria["since"]}')
            
            if 'before' in search_criteria:
                search_parts.append(f'BEFORE {search_criteria["before"]}')
            
            # Combine search criteria
            search_query = ' '.join(search_parts)
            
            status, data = self.imap_connection.search(None, search_query)
            
            if status != 'OK':
                return {'error': 'Search failed'}
            
            email_ids = data[0].split()
            recent_ids = email_ids[-limit:] if limit and len(email_ids) > limit else email_ids
            
            emails = []
            for email_id in reversed(recent_ids):
                status, data = self.imap_connection.fetch(email_id, '(RFC822)')
                
                if status == 'OK':
                    raw_email = data[0][1]
                    email_message = email.message_from_bytes(raw_email)
                    parsed_email = self._parse_email(email_message, email_id)
                    emails.append(parsed_email)
            
            return {
                'success': True,
                'account': account_name,
                'folder': folder,
                'search_criteria': search_criteria,
                'total_matches': len(email_ids),
                'retrieved': len(emails),
                'emails': emails
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def disconnect(self):
        """Disconnect from email servers"""
        try:
            if self.smtp_connection:
                self.smtp_connection.quit()
                self.smtp_connection = None
            
            if self.imap_connection:
                self.imap_connection.logout()
                self.imap_connection = None
            
            return {
                'success': True,
                'message': 'Disconnected from email servers'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_account_summary(self, account_name: str) -> Dict:
        """Get email account summary"""
        if account_name not in self.config['accounts']:
            return {'error': f"Account {account_name} not found"}
        
        account = self.config['accounts'][account_name]
        
        # Try to get folder counts
        folder_counts = {}
        try:
            if self.connect_imap(account_name).get('success'):
                folders = self.get_email_folders(account_name)
                if folders.get('success'):
                    for folder in folders['folders'][:5]:  # First 5 folders
                        self.imap_connection.select(folder)
                        status, data = self.imap_connection.search(None, 'ALL')
                        if status == 'OK':
                            folder_counts[folder] = len(data[0].split())
        except:
            pass
        
        return {
            'account_name': account_name,
            'email': account['email'],
            'added': account.get('added'),
            'smtp_server': account['smtp']['server'],
            'imap_server': account['imap']['server'],
            'folder_counts': folder_counts,
            'last_connection_test': self.test_connection(account_name)
        }