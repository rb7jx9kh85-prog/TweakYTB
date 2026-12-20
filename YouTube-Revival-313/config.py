import ipaddress
import plistlib
import sys

ip = ipaddress.IPv4Address(sys.argv[1])
if not any(ip in ipaddress.ip_network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
    raise SystemExit('IPv4 privée du Mac requise')
sys.stdout.buffer.write(plistlib.dumps({'Host':str(ip)}))
