# Laboratorium 10 - zadanie samodzielne

## 1. Utwardzenie backendu i usługi log

### 1.1. Pierwsza próba wdrożenia securityContext

Stan Podów:

```text
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl get pods -l app=backend -w
NAME                       READY   STATUS    RESTARTS     AGE
backend-65899c5b54-p6vvg   0/1     Error     1 (9s ago)   10s
backend-75bf8bc885-gbzff   1/1     Running   0            5d21h
backend-75bf8bc885-pjnfk   1/1     Running   0            5d21h
backend-65899c5b54-p6vvg   0/1     CrashLoopBackOff   1 (11s ago)   13s

```

Przyczyna błędu:

```text
$ kubectl logs backend-65899c5b54-dpg7g
FileNotFoundError: [Errno 2] No usable temporary directory found in ['/tmp', '/var/tmp', '/usr/tmp', '/app']
```

polecenie logs --previous nie zwrocilo logow, dlatego odczytalem je bez tej flagi

### 1.2. Dodanie zapisywalnego /tmp
w backendzie i log dodano wolumen emptyDir w ram zamontowany w /tmp, dzieki czemu mozna tworzyc pliki tymczasowe przy zachowaniu reszty systemu plikow tylko do odczytu

```
$ kubectl rollout status deployment/backend
deployment "backend" successfully rolled out
```
### 1.3. Weryfikacja zabezpieczeń

```text
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/backend -- id
uid=999(appuser) gid=999(appuser) groups=999(appuser)

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/backend -- touch /etc/test
touch: cannot touch '/etc/test': Read-only file system
command terminated with exit code 1

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/backend -- touch /tmp/test

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/backend -- grep CapEff /proc/1/status
CapEff:	0000000000000000

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/log -- touch /app/test
touch: cannot touch '/app/test': Read-only file system
command terminated with exit code 1

```

### 1.4. Wnioski

read_only odpowiada readOnlyRootFilesystem, 
cap_drop odpowiada capabilities.drop, 
no-new-privileges odpowiada allowPrivilegeEscalation false, 
tmpfs odpowiada emptyDir z medium Memory

strona dzialala poniewaz podczas rolling update Kubernetes pozostawil dzialajaca stara replike backendu, ktora nadal obslugiwala zapytania

CapEff 0000000000000000 oznacza ze proces nie posiada zadnych aktywnych Linux capabilities, czyli dodatkowych uprawnien jadra systemu


## 2. Dane w emptyDir i cache

### 2.1 Pierwsze sprawdzenie hasha
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ curl -s -X POST http://localhost:8080/api/check   -H "Content-Type: application/json"   -d '{"hash":"bc45408273d7e1914b741c3407b0b559764f7876"}'
{"found":false}
```
### 2.2 Dodanie hasha do bazy
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/db -- psql -U breach -d breachdb -c "INSERT INTO leaked_hashes VALUES ('bc45408273d7e1914b741c3407b0b559764f7876');"
INSERT 0 1
```
### 2.3 Usuniecie wpisu z cache
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/redis -- redis-cli DEL 61f68272b9380f81fe6832994faa9b69bea7ff1729af38f07c64694e85ef4e81
1
```
ze wzgledu na zastosowanie HMAC-SHA256 w poprzednim laboratorium kluczem w Redisie jest wynik HMAC obliczony dla hasha hasla
### 2.4 Ponowne sprawdzenie hasha
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ curl -s -X POST http://localhost:8080/api/check \
  -H "Content-Type: application/json" \
  -d '{"hash":"bc45408273d7e1914b741c3407b0b559764f7876"}'
{"found":true}
```

### 2.5 Usuniecie Poda bazy danych i sprawdzenie hasha
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ curl -s -X POST http://localhost:8080/api/check \
  -H "Content-Type: application/json" \
  -d '{"hash":"bc45408273d7e1914b741c3407b0b559764f7876"}'
{"found":true}

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl delete pod -l app=db
pod "db-57d759987c-brxfn" deleted from default namespace

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl get pods -l app=db -w
NAME                  READY   STATUS    RESTARTS   AGE
db-57d759987c-29t6w   1/1     Running   0          2s

^C
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ curl -s -X POST http://localhost:8080/api/check \
  -H "Content-Type: application/json" \
  -d '{"hash":"bc45408273d7e1914b741c3407b0b559764f7876"}'
{"found":true}

```
### 2.6 Weryfikacja zawartosci bazy i logow backendu
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/db -- psql -U breach -d breachdb \
  -c "SELECT count(*) FROM leaked_hashes;"
 count 
-------
    89
(1 row)


[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/db -- psql -U breach -d breachdb \
  -c "SELECT count(*) FROM leaked_hashes WHERE hash='bc45408273d7e1914b741c3407b0b559764f7876';"
 count 
-------
     0
(1 row)


[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl logs -l app=backend --prefix --tail=20 | grep 'bc454'
[pod/backend-75bf8bc885-2q4tc/backend] check: hash=bc454... cache=miss
[pod/backend-75bf8bc885-2q4tc/backend] check: hash=bc454... cache=hit
[pod/backend-75bf8bc885-gbzff/backend] check: hash=bc454... cache=miss
[pod/backend-75bf8bc885-gbzff/backend] check: hash=bc454... cache=miss
[pod/backend-75bf8bc885-gbzff/backend] check: hash=bc454... cache=hit

```
### 2.7 Ponowne usuniecie wpisu z cache i sprawdzenie hasha
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/redis -- redis-cli DEL 61f68272b9380f81fe6832994faa9b69bea7ff1729af38f07c64694e85ef4e81
0 

# przy ostatniej probie DEL zwrocil 0, wpisu nie bylo juz w cache, prawdopodobnie wygasl jego TTL

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ curl -s -X POST http://localhost:8080/api/check \
  -H "Content-Type: application/json" \
  -d '{"hash":"bc45408273d7e1914b741c3407b0b559764f7876"}'
{"found":false}

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl logs -l app=backend --prefix --since=15s
[pod/backend-75bf8bc885-gbzff/backend] check: hash=bc454... cache=miss
```
### 2.8 Wnioski

backend nadal odpowiadal true poniewaz wynik znajdowal sie w cache Redisa

usuniecie Poda bazy spowodowalo usuniecie wolumenu emptyDir, nowy Pod otrzymal pusty katalog danych dlatego PostgreSQL ponownie wykonal init.sql

w Docker Compose nazwany wolumen pgdata zachowuje dane po docker compose down i ponownym up, dopiero down -v usuwa rowniez wolumen

## 3. Skalowanie i awaria uslugi log

### 3.1 Zwiekszenie liczby replik backendu
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl scale deployment backend --replicas 3
deployment.apps/backend scaled

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl get pods -l app=backend
NAME                       READY   STATUS    RESTARTS   AGE
backend-75bf8bc885-2q4tc   1/1     Running   0          35m
backend-75bf8bc885-8k5pp   1/1     Running   0          4s
backend-75bf8bc885-gbzff   1/1     Running   0          5d22h

```
### 3.2 Sprawdzenie DNS
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/frontend -- nslookup backend
Server:		10.43.0.10 # Serwer DNS klastra
Address:	10.43.0.10:53 # adres i port serwera DNS


** server can't find backend.cluster.local: NXDOMAIN

Name:	backend.default.svc.cluster.local
Address: 10.43.222.61 # ClusterIP backendu

** server can't find backend.svc.cluster.local: NXDOMAIN

** server can't find backend.cluster.local: NXDOMAIN

** server can't find backend.svc.cluster.local: NXDOMAIN

** server can't find backend.hstl.put.poznan.pl: SERVFAIL

** server can't find backend.hstl.put.poznan.pl: SERVFAIL

command terminated with exit code 1

```
### 3.3 Rozklad ruchu pomiedzy Podami
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl logs -l app=backend --prefix --tail 5
[pod/backend-75bf8bc885-2q4tc/backend] check: hash=bc454... cache=miss
[pod/backend-75bf8bc885-2q4tc/backend] check: hash=bc454... cache=hit
[pod/backend-75bf8bc885-2q4tc/backend] check: hash=7c4a8... cache=miss
[pod/backend-75bf8bc885-2q4tc/backend] check: hash=7c4a8... cache=hit
[pod/backend-75bf8bc885-2q4tc/backend] check: hash=b5cf4... cache=miss
[pod/backend-75bf8bc885-8k5pp/backend] [2026-12-17 12:19:54 +0000] [7] [INFO] Booting worker with pid: 7
[pod/backend-75bf8bc885-8k5pp/backend] [2026-12-17 12:19:54 +0000] [8] [INFO] Booting worker with pid: 8
[pod/backend-75bf8bc885-8k5pp/backend] W bazie jest 89 hashy
[pod/backend-75bf8bc885-8k5pp/backend] W bazie jest 89 hashy
[pod/backend-75bf8bc885-8k5pp/backend] check: hash=b5cf4... cache=hit
[pod/backend-75bf8bc885-gbzff/backend] check: hash=bc454... cache=hit
[pod/backend-75bf8bc885-gbzff/backend] check: hash=bc454... cache=miss
[pod/backend-75bf8bc885-gbzff/backend] check: hash=bc454... cache=miss
[pod/backend-75bf8bc885-gbzff/backend] check: hash=7c4a8... cache=miss
[pod/backend-75bf8bc885-gbzff/backend] check: hash=b5cf4... cache=hit
```
### 3.4 Przywrocenie konfiguracji z manifestu
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl apply -f k8s/backend.yaml
deployment.apps/backend configured
service/backend unchanged

# sprawdzenie postepu wdrozenia
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl rollout status deployment/backend
deployment "backend" successfully rolled out

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl get pods -l app=backend
NAME                       READY   STATUS    RESTARTS   AGE
backend-75bf8bc885-2q4tc   1/1     Running   0          40m
backend-75bf8bc885-gbzff   1/1     Running   0          5d22h
```
### 3.5 Awaria uslugi log i pomiar czasu odpowiedzi
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl scale deployment log --replicas=0
deployment.apps/log scaled

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl get pods -l app=log
No resources found in default namespace.

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl get svc log
NAME   TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)    AGE
log    ClusterIP   10.43.120.170   <none>        5001/TCP   5d23h

# dns z perspektywy backendu
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/backend -- python -c "import socket; print(socket.gethostbyname('log'))"
10.43.120.170


[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ curl -s -X POST http://localhost:8080/api/check \
  -H "Content-Type: application/json" \
  -d '{"hash":"bc45408273d7e1914b741c3407b0b559764f7876"}' \
  -w 'czas: %{time_total}s\n'
{"found":false}
czas: 1.059059s

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl scale deployment log --replicas=1
deployment.apps/log scaled

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl get pods -l app=log
NAME                   READY   STATUS    RESTARTS   AGE
log-7cc4bf78d5-bgf6l   1/1     Running   0          5s
```
### 3.6 Wnioski
```
nslookup backend w Kubernetesie zwraca jeden adres IP Service, natomiast w Docker Compose przy trzech replikach moze zwrocic trzy adresy IP kontenerow

frontend nie wymagal restartu poniewaz laczy sie ze stalym adresem Service, a Kubernetes automatycznie aktualizuje liste dostepnych Podow

kubectl apply przywrocil dwie repliki poniewaz w backend.yaml zadeklarowano replicas: 2

po zatrzymaniu uslugi log w Kubernetesie Service nadal istnieje i DNS rozpoznaje jego nazwe, co moze skrocic czas oczekiwania w porownaniu z Docker Compose
```

## 4. Zadanie dodatkowe - NetworkPolicy

### 4.1 Komunikacja przed wdrozeniem NetworkPolicy
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/frontend -- wget -qO- -T 3 http://log:5001/health
{"status":"ok"}

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/log -- python -c "import socket; socket.create_connection(('redis', 6379), timeout=2); print('Connected')"
Connected

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/backend -- python -c "import urllib.request; print(urllib.request.urlopen('http://log:5001/health', timeout=3).read().decode())"
{"status":"ok"}

[vitusss2@nixos:~]$ kubectl get networkpolicy
No resources found in default namespace.
```
### 4.2 Konfiguracja NetworkPolicy oraz wdrozenie
```
plik k8s/networkpolicy-log.yaml


[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl apply -f k8s/networkpolicy-log.yaml
networkpolicy.networking.k8s.io/log-isolation created

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl get networkpolicy
NAME            POD-SELECTOR   AGE
log-isolation   app=log        6s

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl describe networkpolicy log-isolation
Name:         log-isolation
Namespace:    default
Created on:   2026-12-17 13:50:18 +0100 CET
Labels:       <none>
Annotations:  <none>
Spec:
  PodSelector:     app=log
  Allowing ingress traffic:
    To Port: 5001/TCP
    From:
      PodSelector: app=backend
  Allowing egress traffic:
    <none> (Selected pods are isolated for egress connectivity)
  Policy Types: Ingress, Egress


```
### 4.3 Komunikacja po wdrozeniu NetworkPolicy
```
[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/frontend -- wget -qO- -T 3 http://log:5001/health
wget: can't connect to remote host (10.43.120.170): Connection refused
command terminated with exit code 1

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/log -- python -c "import socket; socket.create_connection(('redis', 6379), timeout=2); print('Connected')"
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/usr/local/lib/python3.12/socket.py", line 841, in create_connection
    for res in getaddrinfo(host, port, 0, SOCK_STREAM):
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.12/socket.py", line 978, in getaddrinfo
    for res in _socket.getaddrinfo(host, port, family, type, proto, flags):
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
socket.gaierror: [Errno -3] Temporary failure in name resolution
command terminated with exit code 1

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/backend -- python -c "import urllib.request; print(urllib.request.urlopen('http://log:5001/health', timeout=3).read().decode())"
{"status":"ok"}

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl get svc redis
NAME    TYPE        CLUSTER-IP   EXTERNAL-IP   PORT(S)    AGE
redis   ClusterIP   10.43.5.67   <none>        6379/TCP   6d

[vitusss2@nixos:~/Downloads/put 2/vms/lab/breach-checker]$ kubectl exec deploy/log -- python -c "import socket; socket.create_connection(('10.43.5.67', 6379), timeout=2); print('Connected')"
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/usr/local/lib/python3.12/socket.py", line 865, in create_connection
    raise exceptions[0]
  File "/usr/local/lib/python3.12/socket.py", line 850, in create_connection
    sock.connect(sa)
ConnectionRefusedError: [Errno 111] Connection refused
command terminated with exit code 1

```
### 4.4 Wnioski

po wdrozeniu NetworkPolicy frontend utracil mozliwosc polaczenia z log, natomiast backend nadal mogl sie z nim komunikowac

zablokowanie ruchu egress uniemozliwilo usludze log nawet rozwiazanie nazwy redis przez DNS, dodatkowy test z bezposrednim adresem IP rowniez zakonczyl sie odmowa polaczenia

samo utworzenie obiektu NetworkPolicy nie gwarantuje dzialania zabezpieczenia, potrzebny jest komponent sieciowy egzekwujacy zdefiniowane reguly

k3d uruchamia klaster K3s ktory domyslnie posiada kontroler NetworkPolicy, skutecznosc polityki sprawdzilem porownujac komunikacje przed i po jej wdrozeniu



