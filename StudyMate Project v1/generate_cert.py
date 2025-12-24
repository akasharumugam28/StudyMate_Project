"""
SSL Certificate Generator for StudyMate
Generates self-signed SSL certificates for local HTTPS development
"""
import os
from datetime import datetime, timedelta

def generate_self_signed_cert():
    """Generate a self-signed SSL certificate for local development"""
    try:
        from OpenSSL import crypto
        
        # Create ssl directory if it doesn't exist
        ssl_dir = os.path.join(os.path.dirname(__file__), 'ssl')
        os.makedirs(ssl_dir, exist_ok=True)
        
        cert_file = os.path.join(ssl_dir, 'cert.pem')
        key_file = os.path.join(ssl_dir, 'key.pem')
        
        # Check if certificates already exist
        if os.path.exists(cert_file) and os.path.exists(key_file):
            print("✅ SSL certificates already exist")
            return cert_file, key_file
        
        print("🔐 Generating self-signed SSL certificate...")
        
        # Create a key pair
        k = crypto.PKey()
        k.generate_key(crypto.TYPE_RSA, 2048)
        
        # Create a self-signed cert
        cert = crypto.X509()
        cert.get_subject().C = "US"
        cert.get_subject().ST = "State"
        cert.get_subject().L = "City"
        cert.get_subject().O = "StudyMate"
        cert.get_subject().OU = "Development"
        cert.get_subject().CN = "localhost"
        
        # Add Subject Alternative Names for local IPs
        cert.add_extensions([
            crypto.X509Extension(b"subjectAltName", False, 
                b"DNS:localhost,DNS:*.localhost,IP:127.0.0.1,IP:192.168.0.0/16,IP:10.0.0.0/8")
        ])
        
        cert.set_serial_number(1000)
        cert.gmtime_adj_notBefore(0)
        cert.gmtime_adj_notAfter(365*24*60*60)  # Valid for 1 year
        cert.set_issuer(cert.get_subject())
        cert.set_pubkey(k)
        cert.sign(k, 'sha256')
        
        # Save certificate and key
        with open(cert_file, "wb") as f:
            f.write(crypto.dump_certificate(crypto.FILETYPE_PEM, cert))
        
        with open(key_file, "wb") as f:
            f.write(crypto.dump_privatekey(crypto.FILETYPE_PEM, k))
        
        print(f"✅ Certificate generated: {cert_file}")
        print(f"✅ Private key generated: {key_file}")
        
        return cert_file, key_file
        
    except ImportError:
        print("⚠️  pyOpenSSL not installed. Installing...")
        import subprocess
        subprocess.check_call(['pip', 'install', 'pyOpenSSL'])
        print("✅ pyOpenSSL installed. Please run the script again.")
        return None, None
    except Exception as e:
        print(f"❌ Error generating certificate: {e}")
        return None, None

if __name__ == "__main__":
    generate_self_signed_cert()
