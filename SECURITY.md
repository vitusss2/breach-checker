# Bezpieczeństwo obrazów breach-checker

Data skanu: {{DATA}}. Skaner: {{WERSJA}}. Zakres: HIGH i CRITICAL.

| Obraz | Rozmiar (MiB) | HIGH ogółem | CRITICAL ogółem | HIGH z poprawką | CRITICAL z poprawką |
|---|---:|---:|---:|---:|---:|
{{TABELA}}

Frontend przechodzi lint w etapie Node, a obraz produkcyjny zawiera nginx i sprawdzone pliki strony. Produkcyjny backend instaluje zależności aplikacji bez zestawu narzędzi testowych. Oba obrazy produkcyjne przebudowujemy z `--pull`, aby uwzględnić aktualne obrazy bazowe. Dla wpisów bez dostępnej poprawki monitorujemy aktualizacje dostawcy i oceniamy, czy aplikacja używa danego komponentu. Skan powtarzamy po zmianie obrazu bazowego lub zależności oraz po ogłoszeniu istotnej podatności.
