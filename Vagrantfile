Vagrant.configure("2") do |config|
  config.vm.box = "bento/ubuntu-24.04"
  config.vm.hostname = "incident-tracker"

  # Seul le port HTTPS est ouvert, et seulement depuis mon PC.
  config.vm.network "forwarded_port", guest: 443, host: 8443, host_ip: "127.0.0.1"
  
  # La VM n'a pas accès aux fichiers de mon PC.
  config.vm.synced_folder ".", "/vagrant", disabled: true

  config.vm.provider "virtualbox" do |vb|
    vb.memory = 2048
    vb.cpus = 2
  end

  config.vm.provision "ansible" do |ansible|
    ansible.playbook = "deploiement/playbook.yml"
  end
end