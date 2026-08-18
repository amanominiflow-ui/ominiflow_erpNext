const fs = require('fs');
const path = require('path');

console.log('=== VALIDATING OMINIFLOW CONNECTOR APP ===\n');

const appRoot = path.resolve(__dirname);
const requiredFiles = [
    'pyproject.toml',
    'setup.py',
    'requirements.txt',
    'license.txt',
    'README.md',
    'ominiflow_connector/__init__.py',
    'ominiflow_connector/hooks.py',
    'ominiflow_connector/modules.txt',
    'ominiflow_connector/patches.txt',
    'ominiflow_connector/api/__init__.py',
    'ominiflow_connector/api/client.py',
    'ominiflow_connector/api/events.py',
    'ominiflow_connector/config/__init__.py',
    'ominiflow_connector/config/desktop.py',
    'ominiflow_connector/config/docs.py',
    'ominiflow_connector/public/images/ominiflow_logo.png',
    'ominiflow_connector/public/js/ominiflow_connector.bundle.js',
    'ominiflow_connector/ominiflow_connector/__init__.py',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_settings/ominiflow_settings.json',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_settings/ominiflow_settings.py',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_settings/ominiflow_settings.js',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_template_mapping/ominiflow_template_mapping.json',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_template_mapping/ominiflow_template_mapping.py',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_template_mapping/ominiflow_template_mapping.js',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_template_variable_item/ominiflow_template_variable_item.json',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_template_variable_item/ominiflow_template_variable_item.py',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_notification_log/ominiflow_notification_log.json',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_notification_log/ominiflow_notification_log.py',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_notification_log/ominiflow_notification_log.js',
];

let missing = 0;
for (const relPath of requiredFiles) {
    const fullPath = path.join(appRoot, relPath);
    if (!fs.existsSync(fullPath)) {
        console.error(`❌ MISSING FILE: ${relPath}`);
        missing++;
    } else {
        console.log(`✅ FOUND: ${relPath}`);
    }
}

console.log(`\nFiles Check: ${missing === 0 ? 'ALL REQUIRED FILES PRESENT' : `${missing} MISSING FILES`}\n`);

// Validate JSON files
const jsonFiles = [
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_settings/ominiflow_settings.json',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_template_mapping/ominiflow_template_mapping.json',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_template_variable_item/ominiflow_template_variable_item.json',
    'ominiflow_connector/ominiflow_connector/doctype/ominiflow_notification_log/ominiflow_notification_log.json',
];

let jsonErrors = 0;
for (const jf of jsonFiles) {
    try {
        const content = fs.readFileSync(path.join(appRoot, jf), 'utf8');
        const parsed = JSON.parse(content);
        if (!parsed.doctype || parsed.doctype !== 'DocType') {
            console.error(`❌ ${jf}: Missing doctype = 'DocType'`);
            jsonErrors++;
        } else if (!parsed.name) {
            console.error(`❌ ${jf}: Missing name field`);
            jsonErrors++;
        } else if (!Array.isArray(parsed.fields)) {
            console.error(`❌ ${jf}: fields is not an array`);
            jsonErrors++;
        } else {
            console.log(`✅ VALID JSON DOCTYPE: ${parsed.name} (${parsed.fields.length} fields)`);
        }
    } catch (e) {
        console.error(`❌ JSON PARSE ERROR in ${jf}: ${e.message}`);
        jsonErrors++;
    }
}

console.log(`\nDocType Schema Check: ${jsonErrors === 0 ? 'ALL DOCTYPES VALID' : `${jsonErrors} ERRORS FOUND`}\n`);
