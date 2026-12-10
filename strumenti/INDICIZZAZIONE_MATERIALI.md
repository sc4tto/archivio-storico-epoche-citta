# Indicizzatore locale v0.8.0

Non carica, copia o pubblica documenti. Legge scheda.json e identifica le opere tramite id, id_opera, opera_id o prefisso LET- della cartella, verificato sul catalogo. Esplora le sottocartelle documentali senza imporre nomi di categoria. Ignora README, file di sistema e collegamenti simbolici. Calcola SHA-256 e dimensione; ogni materiale resta privato e con diritti da verificare. L'inventario rileva duplicati senza cancellarli.

Esempio PowerShell dalla radice del repository aggiornato:

```powershell
py strumenti/indicizza_materiali_v080.py --archive "$env:USERPROFILE\Desktop\github\Archivio_letterario_epoche_citta" --export "$env:USERPROFILE\Desktop\inventario_letterario_privato.json"
```

L'output deve restare fuori da qualsiasi repository Git. Non condividerlo o pubblicarlo: contiene nomi e percorsi relativi dei file. Il comando non sovrascrive un inventario esistente: scegliere un nuovo nome per ogni scansione. Il confronto delle impronte tra inventari permette di individuare modifiche; la scansione ricalcola tutte le impronte. L'autorizzazione e il trasferimento pubblico dei singoli materiali richiederanno una procedura distinta. I test usano cartelle sintetiche; la compatibilità con l'archivio reale va controllata localmente.
