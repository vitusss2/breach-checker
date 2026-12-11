#1 ----------------------------------------------------
# TYPE log_attempts_total counter
log_attempts_total{found="false"} 16.0
log_attempts_total{found="true"} 23.0


# dane z wykresu
23
16

# prywatnosc
etykieta jest found a nie hash_prefix poniewaz na podstawie pierwszych 5 znakow hasha mozna znacznie zawezic poszukiwania znanych hashow hasel
dotyczy to rowniez zasady data minimization czyli przechowywania informacji niezbednych do osiagniecia celu

# cardinality (liczba szeregow czasowych)
etykieta found daje dwie mozliwosci: true oraz false, co daje dwie dane do mierzenia i wyswietlania na wykresie
hashe dla kazdego hasla sa inne co samo w sobie daloby 1 048 576 mozliwych wartosci (nie od razu, ale by sie zapelnialo)

# docker compose up -d --build log
licznik jest obiektem pythona przechowywanym w pamieci ram dzialajacego procesu dlatego po zbudowaniu (po zmianie obrazu) stary proces jest zakanczany i zaczyna sie nowy
docker compose restart log rowniez zacznie nowy proces


#2 ----------------------------------------------------
build-log job na zielono:
https://github.com/vitusss2/breach-checker/actions/runs/48368555044/job/148534118918

wynik kroku Usługa log zapisała próbę:

Run docker compose logs log | grep "'hash_prefix': '7c4a8'"
  docker compose logs log | grep "'hash_prefix': '7c4a8'"
  shell: /usr/bin/bash -e {0}
  env:
    POSTGRES_DB: breachdb
    POSTGRES_USER: breach
    POSTGRES_PASSWORD: haslo-tylko-dla-ci
    COMPOSE_FILE: docker-compose.yml:docker-compose.ci.yml
    FRONTEND_IMAGE: ghcr.io/vitusss2/breach-checker-frontend:e3ad09c6cd223166f619712d32955fc7ab3a071b
    BACKEND_IMAGE: ghcr.io/vitusss2/breach-checker-backend:e3ad09c6cd223166f619712d32955fc7ab3a071b
    LOG_IMAGE: ghcr.io/vitusss2/breach-checker-log:e3ad09c6cd223166f619712d32955fc7ab3a071b
time="2026-12-09T18:02:44Z" level=warning msg="The \"GRAFANA_PASSWORD\" variable is not set. Defaulting to a blank string."
log-1  | log: {'time': '2026-12-09T18:02:44+00:00', 'hash_prefix': '7c4a8', 'found': True}


ponieważ same poprawne zakonczenie build-log nie oznacza ze mikrousluga prawidlowo wspolpracuje z backendem
test dymny pozwala na wykrycie problemu z komunikacja lub rejestrowaniem zdarzen ktore pozostaja niewidoczne dla uzytkownika



#3 ----------------------------------------------------
{
  "found": false
}
 czas: 0.024232s

{
  "found": false
}
 czas: 0.008773s

{
  "found": true
}
 czas: 0.013276s

{
  "found": true
}
 czas: 16.059127s

127.0.0.1:6379> TTL "bc45408273d7e1914b741c3407b0b559764f7876"
(integer) 145
127.0.0.1:6379> DEL "bc45408273d7e1914b741c3407b0b559764f7876"
(integer) 1
127.0.0.1:6379> TTL "bc45408273d7e1914b741c3407b0b559764f7876"
(integer) -2


backend-1  | check: hash=bc454... cache=miss
backend-1  | check: hash=bc454... cache=hit
backend-1  | check: hash=bc454... cache=miss
backend-1  | check: hash=bc454... cache=niedostępny



poniewaz wystepowal cache=hit i backend odczytuje dane z redisa ktore byly nie aktualne

mozna podczas aktualizacji bazy danych SQL usunac odpowiedni wpis z redisa lub od razu zaktualizowac rowniez odpowiadajacy mu wpis w redisie
zmniejszenie ttl ograniczylo by czas wystepowania bledu ale nie rozwiazalo by problemu calkowicie

bez except wyjatek zwiazany z niedostepnoscia redisa przerwalby wykonywanie funkcji i backend nie przeszedlby do odczytu SQL a uzytkownik otrzymalby http 500












