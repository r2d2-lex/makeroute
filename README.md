### 1

```shell
sudo apt update
sudo apt install ipset
sudo ipset create bypass_vpn hash:net
sudo iptables -t mangle -A OUTPUT -m set --match-set bypass_vpn dst -j MARK --set-mark 0x1
# Создаем правило: пакеты с меткой 0x1 использовать таблицу 100
sudo ip rule add fwmark 0x1 table 100

# Добавляем в таблицу 100 маршрут через ваш локальный шлюз
sudo ip route add default via 192.168.0.1 dev enp1s0 table 100
sudo ip route flush cache
```


Если хотите, чтобы весь помеченный трафик автоматически выходил с адресом физического интерфейса, добавьте маскарадинг:
```shell
sudo iptables -t nat -I POSTROUTING 1 -m mark --mark 0x1 -o enp1s0 -j MASQUERADE
```