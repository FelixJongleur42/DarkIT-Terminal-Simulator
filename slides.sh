#!/bin/bash

# Verzeichnis für Text-Bilder
IMG_DIR="./slides_text"
mkdir -p "$IMG_DIR"

# Breite und Höhe
WIDTH=720
HEIGHT=480

# Schriftart und -größe
FONT="Arial"
FONTSIZE=36

# Array mit Sprüchen
declare -a QUOTES=(
    "I turned Dark Mode on. For my life."
    "Dark IT: We fix bugs… mostly at night."
    "Welcome to the Dark Side – we have root access."
    "Dark IT: Because light mode is for externals."
    "My code works in Dark Mode only."
    "Dark IT – Where your errors go to hide."
    "I don’t do light mode. I’m a developer, not a psychopath."
    "Dark IT Crew: We solve problems you don’t know you have."
    "Deploying in the dark. What could go wrong?"
    "Dark IT: Like Normal IT, but with more caffeine."
    "Let’s Go Beyond the Lights… Welcome to Dark IT"
    "Beschleunigen Sie Ihre KI‑Transformation… ohne dass der Boss es merkt."
    "Operative Effizienz steigern… in der Dunkelheit der Serverräume."
    "Produktivität erhöhen – powered by mysterious scripts."
    "Compliance sichern… solange niemand die Logs liest."
    "Innovation vorantreiben… im Schatten der IT-Abteilung."
    "Sicherheit gewährleisten… auch wenn niemand hinschaut."
    "Kosteneinsparungen realisieren… durch geheime Optimierungen."
    "We run code you’re not allowed to see."
    "Dark IT: Where bugs come to hide."
    "In the darkness, every merge is perfect."
)

# Erweiterte Funktion zum Umbruch
# - maximale Zeilenlänge: 30 Zeichen
# - bevorzugt Umbruch bei Leerzeichen (Wortgrenzen)
# - wenn kein Leerzeichen innerhalb der ersten 30 Zeichen vorhanden ist,
#   wird als letzte Möglichkeit bei '-' gebrochen
# - falls noch immer nicht möglich, wird hart bei 30 Zeichen gebrochen
wrap_text() {
    local text="$1"
    echo "$text" | awk -v max=30 '
    {
        # Ersetze Komma, Punkt und Doppelpunkt durch das Zeichen + Zeilenumbruch
        line=$0
        gsub(/([,:.])/,"\1\n",line)
        n=split(line,parts,/\n/)
        for (i=1;i<=n;i++) {
            s=parts[i]
            # Trim
            sub(/^[ \t]+/,"",s); sub(/[ \t]+$/,"",s)
            while (length(s) > 0) {
                if (length(s) <= max) { print s; break }
                prefix = substr(s,1,max)
                # Suche letztes Leerzeichen innerhalb des Prefix
                pos=0
                for (j=max;j>=1;j--) if (substr(prefix,j,1) == " ") { pos=j; break }
                if (pos>0) {
                    print substr(s,1,pos-1)
                    s = substr(s,pos+1)
                    sub(/^[ \t]+/,"",s)
                } else {
                    # kein Leerzeichen: suche '-' innerhalb Prefix (letzte Position)
                    hy=0
                    for (j=max;j>=1;j--) if (substr(prefix,j,1) == "-") { hy=j; break }
                    if (hy>0) {
                        print substr(s,1,hy)
                        s = substr(s,hy+1)
                    } else {
                        # harte Trennung bei max
                        print prefix
                        s = substr(s,max+1)
                    }
                    sub(/^[ \t]+/,"",s)
                }
            }
        }
    }'
}

# Bilder generieren
i=1
for quote in "${QUOTES[@]}"; do
    # Text umbrechen
    WRAPPED=$(wrap_text "$quote")
    
    OUTPUT_FILE="$IMG_DIR/$(printf "%03d.png" $i)"
    
    # Bild erzeugen
    magick convert -size ${WIDTH}x${HEIGHT} \
           xc:black \
           -font "$FONT" -pointsize $FONTSIZE \
           -fill white -gravity center \
           -annotate +0+0 "$WRAPPED" \
           "$OUTPUT_FILE"
    
    i=$((i+1))
done

echo "Bilder generiert in $IMG_DIR"
