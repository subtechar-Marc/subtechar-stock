import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from supabase import create_client, Client

# Esto lee las llaves que configuraremos después
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 Hola Marc! Enviame una foto con el comando /alta para cargar stock.")

async def alta_stock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        # Sacamos los datos del texto de la foto
        args = update.message.caption.split()[1:] 
        marca, modelo, cant, precio, sucursal = args

        # Descargamos la foto que mandaste
        file = await context.bot.get_file(update.message.photo[-1].file_id)
        file_path = f"{file.file_id}.jpg"
        await file.download_to_drive(file_path)

        # La subimos a Supabase Storage
        with open(file_path, 'rb') as f:
            supabase.storage.from_('fotos_stock').upload(file_path, f)
        
        img_url = supabase.storage.from_('fotos_stock').get_public_url(file_path)

        # Guardamos en la base de datos
        supabase.table("inventario").insert({
            "marca": marca, "modelo": modelo, "cantidad": int(cant),
            "precio_venta": float(precio), "sucursal_id": int(sucursal),
            "categoria_id": 1, "estado_id": 1, "imagen_url": img_url
        }).execute()
        
        os.remove(file_path)
        await update.message.reply_text(f"✅ ¡{marca} {modelo} guardado!")
    except Exception as e:
        await update.message.reply_text(f"❌ Error: Revisa el formato.")

if __name__ == '__main__':
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO & filters.CaptionRegex(r'\/alta'), alta_stock))
    app.run_polling()