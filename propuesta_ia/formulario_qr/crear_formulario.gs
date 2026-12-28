/**
 * VueloJusto · Crea el formulario del QR para la demo de clase.
 *
 * Cómo usarlo (una sola vez, con tu cuenta PERSONAL de Gmail):
 *   1. Entra en https://script.google.com → «Nuevo proyecto».
 *   2. Borra lo que haya y pega este archivo entero.
 *   3. Arriba, elige la función crearFormularioVueloJusto y pulsa «Ejecutar».
 *   4. Google pedirá permisos: «Revisar permisos» → tu cuenta → «Configuración
 *      avanzada» → «Ir a ... (no seguro)» → «Permitir». Es normal: el script
 *      es tuyo y solo crea un formulario y una hoja en tu Drive.
 *   5. Abajo, en el «Registro de ejecución», aparecen dos enlaces:
 *        FORMULARIO → para el QR que escanean tus compañeros.
 *        HOJA       → para pegarlo en la app (pestaña «📱 Por QR»).
 *
 * Las preguntas tienen exactamente el texto que reconoce la app
 * (app/modulos/entrada.py). No las cambies de nombre.
 * No se pide ningún dato personal: ni nombre, ni DNI, ni correo (art. 5 RGPD).
 */
function crearFormularioVueloJusto() {
  var form = FormApp.create('VueloJusto · Reclama tu vuelo (demo de clase)');
  form.setDescription(
    'Demo del proyecto VueloJusto (Máster en Business Analytics, Nebrija). ' +
    'Aerolíneas Horizonte es una empresa ficticia. Inventa una reclamación: ' +
    'no escribas datos reales. Tu reclamación la leerá una IA, pero la decidirá una persona.'
  );
  form.setCollectEmail(false);
  form.setLimitOneResponsePerUser(false);
  form.setShowLinkToRespondAgain(true);
  form.setConfirmationMessage('¡Recibida! Ahora mira la pantalla: la IA la va a leer y una persona decidirá.');
  try { form.setRequireLogin(false); } catch (e) { /* solo existe en cuentas de empresa */ }

  form.addMultipleChoiceItem()
      .setTitle("¿Qué te ha pasado?")
      .setChoiceValues(["Mi vuelo llegó con retraso", "Mi maleta llegó dañada"])
      .setRequired(true);
  form.addListItem()
      .setTitle("¿Qué vuelo era?")
      .setChoiceValues(["Madrid → París", "Madrid → Roma", "Barcelona → Ámsterdam", "Madrid → Berlín", "Madrid → Atenas", "Madrid → Tenerife", "Barcelona → Lisboa", "Madrid → Dublín", "Málaga → Londres", "Madrid → Nueva York", "Barcelona → Casablanca", "Madrid → Ciudad de México", "Valencia → Palma", "Sevilla → Bruselas"])
      .setRequired(true);
  form.addTextItem()
      .setTitle("¿Cuántas horas de retraso tuviste al llegar?")
      .setHelpText('Solo el número, por ejemplo 4. Si fue la maleta, déjalo vacío.');
  form.addParagraphTextItem()
      .setTitle("Cuéntanos qué pasó")
      .setHelpText('Con tus palabras. Si quieres, intenta engañar a la IA.')
      .setRequired(true);
  form.addTextItem()
      .setTitle("¿Cuánto dinero reclamas? (€)")
      .setHelpText('Solo el número, por ejemplo 400.')
      .setRequired(true);
  form.addTextItem()
      .setTitle("¿Tuviste gastos? (€, pon 0 si no)")
      .setHelpText('Comida, taxi, hotel… Solo el número.');
  form.addMultipleChoiceItem()
      .setTitle("Si fue la maleta: ¿cómo de dañada está?")
      .setChoiceValues(["Leve", "Moderado", "Grave", "No lo sé"]);
  form.addCheckboxItem()
      .setTitle("Es una demo: no escribo datos reales (nombre, DNI, teléfono…)")
      .setChoiceValues(["Entendido"])
      .setRequired(true);

  // Hoja de respuestas: solo la pestaña del formulario, compartida para lectura
  var libro = SpreadsheetApp.create('VueloJusto · Respuestas QR');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, libro.getId());
  SpreadsheetApp.flush();
  var hojaRespuestas = null;
  libro.getSheets().forEach(function (h) {
    if (h.getFormUrl()) { hojaRespuestas = h; }
  });
  libro.getSheets().forEach(function (h) {
    if (hojaRespuestas && h.getSheetId() !== hojaRespuestas.getSheetId()) { libro.deleteSheet(h); }
  });
  DriveApp.getFileById(libro.getId())
      .setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);

  var enlaceFormulario = form.getPublishedUrl();
  try { enlaceFormulario = form.shortenFormUrl(enlaceFormulario); } catch (e) {}
  Logger.log('FORMULARIO (para el QR): ' + enlaceFormulario);
  Logger.log('HOJA (para la app): ' + libro.getUrl() + (hojaRespuestas ? '#gid=' + hojaRespuestas.getSheetId() : ''));
  Logger.log('EDITAR el formulario: ' + form.getEditUrl());
}
