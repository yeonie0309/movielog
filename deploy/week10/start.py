"""Configure the approved EC2 via SSH; never put credentials in command arguments."""
import json
import subprocess
import provision as p

def remote_setup():
    db=p.aws('rds','describe-db-instances',DBInstanceIdentifier=p.state['db_id'])['DBInstances'][0]
    if db['DBInstanceStatus']!='available':raise SystemExit('RDS is not available yet; no changes made.')
    p.state['db_host']=db['Endpoint']['Address'];p.save()
    bootstrap=p.PRIVATE/'bootstrap.json';bootstrap.touch(mode=0o600)
    bootstrap.write_text(json.dumps({'host':p.state['db_host'],'masterPassword':p.state['master_password'],'appPassword':p.state['app_password']}))
    env=p.PRIVATE/'production.env';env.touch(mode=0o600)
    env.write_text('\n'.join([
      'NODE_ENV=production','PORT=3000','DB_HOST='+p.state['db_host'],'DB_PORT=3306',
      'DB_NAME=movie_db','DB_USER=movie_app','DB_PASSWORD='+p.state['app_password'],
      'DB_SSL=true','DB_SSL_CA_FILE=/etc/movielog/rds-ca.pem',
      'JWT_SECRET='+p.state['jwt_secret'],'JWT_ACCESS_EXPIRATION=3600',
      'FRONTEND_ORIGIN=http://localhost:5173','API_PREFIX=v8','']))
    common=['-i',str(p.PRIVATE/'ssh.pem'),'-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(p.PRIVATE/'known_hosts')]
    host='ec2-user@'+p.state['public_ip']
    def run(args):
        result=subprocess.run(args,capture_output=True,text=True)
        if result.returncode:raise RuntimeError('Remote configuration failed; no credential output emitted.')
        return result.stdout
    run(['scp',*common,str(bootstrap),str(env),host+':/tmp/week10/'])
    result=run(['ssh',*common,host,
      'sudo chmod 600 /tmp/week10/bootstrap.json /tmp/week10/production.env && '
      'sudo env BOOTSTRAP_ENV_FILE=/tmp/week10/bootstrap.json /opt/node/bin/node /tmp/week10/bootstrap-db.cjs && '
      'sudo install -m 600 -o root -g root /tmp/week10/production.env /etc/movielog/production.env && '
      'sudo rm /tmp/week10/bootstrap.json /tmp/week10/production.env && '
      'sudo systemctl enable --now movielog && /opt/node/bin/node --version && '
      'sudo systemctl is-enabled movielog && sudo systemctl is-active movielog'])
    (p.ROOT.parent.parent/'evidence/week10-backend/service-start.txt').write_text(result)
    print('RDS initialized explicitly; non-root systemd service started. SSH session closed.')

if __name__=='__main__':remote_setup()
