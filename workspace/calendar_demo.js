// Integração Google Workspace: cria eventos de visita no Google Calendar
// a partir dos atendimentos extraídos (conta de serviço ou OAuth).
// Pré-requisito: npm i googleapis dotenv && credenciais OAuth em .env
require("dotenv").config();
const { google } = require("googleapis");

async function main() {
  const auth = new google.auth.GoogleAuth({
    keyFile: process.env.GOOGLE_APPLICATION_CREDENTIALS,
    scopes: ["https://www.googleapis.com/auth/calendar"],
  });
  const calendar = google.calendar({ version: "v3", auth });
  const evento = {
    summary: "Visita domiciliar — paciente (dado sintético)",
    description: "Agendamento gerado pelo pipeline gcp-saude-demo a partir de dado estruturado.",
    start: { dateTime: "2027-01-05T09:00:00-03:00" },
    end:   { dateTime: "2027-01-05T10:00:00-03:00" },
  };
  const res = await calendar.events.insert({ calendarId: "primary", requestBody: evento });
  console.log("evento criado:", res.data.htmlLink);
}
main().catch((e) => { console.error(e.message); process.exit(1); });
