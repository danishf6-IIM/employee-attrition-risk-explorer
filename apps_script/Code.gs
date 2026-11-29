const PROPERTY_API_URL = 'ATTRITION_API_URL';
const PROPERTY_API_KEY = 'ATTRITION_API_KEY';

function doGet() {
  return HtmlService.createTemplateFromFile('Index')
    .evaluate()
    .setTitle('Employee Attrition Risk Explorer')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

function predict(profile) {
  const apiUrl = PropertiesService.getScriptProperties().getProperty(PROPERTY_API_URL);
  const apiKey = PropertiesService.getScriptProperties().getProperty(PROPERTY_API_KEY);
  if (!apiUrl || !apiKey) {
    throw new Error('The prediction service is not configured. Set ATTRITION_API_URL and ATTRITION_API_KEY in Script Properties.');
  }

  const response = UrlFetchApp.fetch(`${apiUrl}/predict`, {
    method: 'post',
    contentType: 'application/json',
    headers: { Authorization: `Bearer ${apiKey}` },
    payload: JSON.stringify(profile),
    muteHttpExceptions: true,
  });
  const status = response.getResponseCode();
  const body = JSON.parse(response.getContentText());
  if (status !== 200) {
    throw new Error(body.detail || 'The prediction service returned an error.');
  }
  return body;
}
