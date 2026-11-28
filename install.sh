#!/usr/bin/env bash
# DistroClean Tek Tık Kurulum Betiği
# Bu betik DistroClean'i ~/.local/bin dizinine kopyalar, böylece terminalden doğrudan 'distroclean' yazarak çalıştırabilirsiniz.

set -e

INSTALL_DIR="$HOME/.local/bin"
SOURCE_FILE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/distroclean.py"

echo "DistroClean kuruluyor..."
mkdir -p "$INSTALL_DIR"

cp "$SOURCE_FILE" "$INSTALL_DIR/distroclean"
chmod +x "$INSTALL_DIR/distroclean"

echo "✔ Kurulum tamamlandı: $INSTALL_DIR/distroclean"

# PATH kontrolü
if [[ ":$PATH:" != *":$INSTALL_DIR:"* ]]; then
    echo "⚠️ Uyarı: $INSTALL_DIR dizini PATH değişkeninizde bulunmuyor."
    echo "Terminalinizin yapılandırma dosyasına (~/.bashrc veya ~/.zshrc) şu satırı ekleyebilirsiniz:"
    echo '  export PATH="$HOME/.local/bin:$PATH"'
else
    echo "🎉 Artık terminalde doğrudan 'distroclean' yazarak çalıştırabilirsiniz!"
fi
