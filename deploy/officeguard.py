"""Fail-closed network gate for ONLYOFFICE on the existing single-node cluster."""
import os,subprocess,time,json,re,shlex
from kubernetes import client,config
config.load_incluster_config();api=client.CoreV1Api();NS='ai-assistant'
def cmd(*args,check=True):return subprocess.run(args,capture_output=True,check=check)
def rule(chain,*args):
 if cmd('iptables','-w','-C',chain,*args,check=False).returncode:cmd('iptables','-w','-I',chain,'1',*args)
for name in ['AI-OFFICE-PODS','AI-OFFICE-API','AI-OFFICE-DNS']:cmd('ipset','create',name,'hash:ip','-exist')
rules=['*filter',':AI-OFFICE-EGRESS - [0:0]','-F AI-OFFICE-EGRESS','-A AI-OFFICE-EGRESS -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT','-A AI-OFFICE-EGRESS -m set --match-set AI-OFFICE-API dst -p tcp --dport 8080 -j ACCEPT','-A AI-OFFICE-EGRESS -m set --match-set AI-OFFICE-DNS dst -p udp --dport 53 -j ACCEPT','-A AI-OFFICE-EGRESS -m set --match-set AI-OFFICE-DNS dst -p tcp --dport 53 -j ACCEPT','-A AI-OFFICE-EGRESS -j DROP','COMMIT']
subprocess.run(['iptables-restore','--noflush','--wait'],input='\n'.join(rules)+'\n',text=True,check=True)
rule('FORWARD','-m','set','--match-set','AI-OFFICE-PODS','src','-j','AI-OFFICE-EGRESS')
rule('INPUT','-m','set','--match-set','AI-OFFICE-PODS','src','-j','DROP')
def sync(name,ips):
 old={line.split()[2] for line in cmd('ipset','save',name).stdout.decode().splitlines() if line.startswith('add ')}
 for ip in ips-old:cmd('ipset','add',name,ip,'-exist')
 for ip in old-ips:cmd('ipset','del',name,ip,check=False)
def endpoints(name,namespace):return {a.ip for s in (api.read_namespaced_endpoints(name,namespace).subsets or []) for a in (s.addresses or []) if ':' not in a.ip}
while True:
 try:
  sync('AI-OFFICE-API',endpoints('ai-assistant-api',NS));sync('AI-OFFICE-DNS',endpoints('kube-dns','kube-system'))
  active=set();active_ids=set()
  for pod in api.list_namespaced_pod(NS,label_selector='app=onlyoffice').items:
   if pod.spec.node_name!=os.environ['NODE_NAME'] or not pod.status.pod_ip:continue
   ip=pod.status.pod_ip
   if ':' in ip or any(':' in entry.ip for entry in (pod.status.pod_i_ps or [])):continue
   active.add(ip);active_ids.add(pod.metadata.uid);cmd('ipset','add','AI-OFFICE-PODS',ip,'-exist')
   neighbors=json.loads(cmd('ip','-j','neigh','show','to',ip).stdout);mac=next((n.get('lladdr') for n in neighbors if n.get('lladdr')),None)
   if not mac:
    cmd('ping','-c','1','-W','1',ip,check=False);neighbors=json.loads(cmd('ip','-j','neigh','show','to',ip).stdout);mac=next((n.get('lladdr') for n in neighbors if n.get('lladdr')),None)
   if not mac or not re.fullmatch(r'[0-9a-fA-F:]{17}',mac):continue
   for chain in ['INPUT','FORWARD']:
    args=['-m','mac','--mac-source',mac,'-m','comment','--comment','onlyoffice:'+pod.metadata.uid,'-j','DROP']
    if cmd('ip6tables','-w','-C',chain,*args,check=False).returncode:cmd('ip6tables','-w','-I',chain,'1',*args)
   conditions=pod.status.conditions or []
   if not any(c.type=='office.network/Restricted' and c.status=='True' for c in conditions):
    api.patch_namespaced_pod_status(pod.metadata.name,NS,{'status':{'conditions':[{'type':'office.network/Restricted','status':'True','reason':'NodeFirewallInstalled','message':'Only assistant API and DNS egress permitted'}]}})
  for chain in ['INPUT','FORWARD']:
   for line in cmd('ip6tables','-w','-S',chain).stdout.decode().splitlines():
    args=shlex.split(line);ids=[a.split(':',1)[1] for a in args if a.startswith('onlyoffice:')]
    if ids and ids[0] not in active_ids:cmd('ip6tables','-w','-D',*args[1:])
  sync('AI-OFFICE-PODS',active);open('/tmp/officeguard-ready','w').close()
 except Exception as error:print(type(error).__name__,flush=True)
 time.sleep(2)
