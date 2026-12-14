function onOpen() {
  const ui = SpreadsheetApp.getUi();
  ui.createMenu('Backlink Tools')
    .addItem('Upload CSV Files', 'showUploadDialog')
    .addItem('Setup API Input Sheet', 'setupApiInputSheet')
    .addItem('Fetch from Semrush API', 'fetchAndProcessSemrushAPI')
    .addItem('Setup "How To Use" Box', 'setupHowToUseBox')
    .addToUi();
}

/**
 * Run this function to generate the "HOW TO USE" box on the Index sheet immediately.
 */
function setupHowToUseBox() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let indexSheet = ss.getSheetByName("Index");
  if (!indexSheet) {
    indexSheet = ss.getSheetByName("Sheet1");
    if (!indexSheet) return; // If neither exists, we can't write to it yet
  }

  // Break apart any previous merges to prevent errors
  indexSheet.getRange("H1:K20").breakApart();

  // Format Title (Merge H1:I1)
  const howToUseTitleRange = indexSheet.getRange("H1:I1");
  howToUseTitleRange.merge();
  howToUseTitleRange.setValue("HOW TO USE");
  howToUseTitleRange.setBackground("#FF0000"); // Red
  howToUseTitleRange.setFontColor("#FFFFFF");
  howToUseTitleRange.setFontWeight("bold");
  howToUseTitleRange.setHorizontalAlignment("center");
  howToUseTitleRange.setVerticalAlignment("middle");
  howToUseTitleRange.setBorder(true, true, true, true, true, true);

  // Table Data (H2:I7)
  const stepsData = [
    ["Step 1", "Go to GOOGLE SERPs SCRAPER TOOL and download its extension."],
    ["Step 2", "For every keyword you search on Google, download the CSV file of the list of URIs of competitors for that keyword through this extension."],
    ["Step 3", "Choose your method for Semrush data:\n• Option A (CSV): Go to SEMRUSH, search every URL, and download the CSV with the 'Links per ref. domain = 1' filter.\n• Option B (API): Click 'Backlink Tools' -> 'Setup API Input Sheet'. Paste your API Key and URLs."],
    ["Step 4", "Process the data:\n• For Option A: Click 'Backlink Tools' -> 'Upload CSV Files'.\n• For Option B: Click 'Backlink Tools' -> 'Fetch from Semrush API'."],
    ["Step 5", "When prompted, choose whether to clear existing data before importing or add to existing data."]
  ];

  const stepsRange = indexSheet.getRange(2, 8, stepsData.length, 2); // Row 2, Col 8 (H) to 9 (I)
  stepsRange.setValues(stepsData);
  stepsRange.setWrap(true);
  stepsRange.setVerticalAlignment("top");
  stepsRange.setBorder(true, true, true, true, true, true);
  
  // Format Column H specifically for Step names
  const stepColRange = indexSheet.getRange(2, 8, stepsData.length, 1);
  stepColRange.setFontWeight("bold");
  stepColRange.setHorizontalAlignment("center");
  
  // Format Column I specifically for instructions
  const instructionsColRange = indexSheet.getRange(2, 9, stepsData.length, 1);
  instructionsColRange.setHorizontalAlignment("left");

  // Note text (Merge H8:I8)
  const noteRange = indexSheet.getRange(2 + stepsData.length, 8, 1, 2);
  noteRange.merge();
  noteRange.setValue("Note: 'Root' is the final sheet after applying every filter.");
  noteRange.setWrap(true);
  noteRange.setFontStyle("italic");
  noteRange.setBorder(true, true, true, true, true, true);
}

/**
 * Shows the HTML modal dialog for uploading CSVs.
 */
function showUploadDialog() {
  const html = HtmlService.createHtmlOutputFromFile('UploadDialog')
      .setWidth(600)
      .setHeight(480)
      .setTitle('Upload CSV Files');
  SpreadsheetApp.getUi().showModalDialog(html, 'Upload CSV Files');
}

/**
 * Processes a batch of uploaded CSV files.
 * @param {Array} filesData Array of objects containing {filename, content}
 * @param {boolean} shouldClearSheet True if we should clear the existing data before adding
 * @return {Object} Statistics about the batch
 */
function processBatch(filesData, shouldClearSheet) {
  const TARGET_HEADERS = [
    "Page ascore", "Source url", "Target url", "Anchor", 
    "Nofollow", "Text", "Frame", "Form", "Image", "Sitewide"
  ];
  
  let validFiles = 0;
  let invalidFilesCount = 0;
  let invalidFileNames = [];
  let combinedData = [];

  for (let i = 0; i < filesData.length; i++) {
    const file = filesData[i];
    try {
      const csvData = Utilities.parseCsv(file.content);
      
      if (csvData.length <= 1) {
        invalidFilesCount++;
        invalidFileNames.push(file.filename + " (Empty)");
        continue;
      }
      
      const fileHeaders = csvData[0];
      
      // Basic validation to ensure it's a valid backlinks export
      if (!fileHeaders.includes("Source url") || !fileHeaders.includes("Target url")) {
        invalidFilesCount++;
        invalidFileNames.push(file.filename);
        continue;
      }
      
      validFiles++;
      const dataRows = csvData.slice(1);
      
      const getIdx = (name) => fileHeaders.indexOf(name);
      const idx_page_ascore = getIdx("Page ascore");
      const idx_source_url = getIdx("Source url");
      const idx_target_url = getIdx("Target url");
      const idx_anchor = getIdx("Anchor");
      const idx_nofollow = getIdx("Nofollow");
      const idx_text = getIdx("Text");
      const idx_frame = getIdx("Frame");
      const idx_form = getIdx("Form");
      const idx_image = getIdx("Image");
      const idx_sitewide = getIdx("Sitewide");
      
      for(let j = 0; j < dataRows.length; j++) {
         const row = dataRows[j];
         const newRow = [
           idx_page_ascore !== -1 ? row[idx_page_ascore] : "",
           idx_source_url !== -1 ? row[idx_source_url] : "",
           idx_target_url !== -1 ? row[idx_target_url] : "",
           idx_anchor !== -1 ? row[idx_anchor] : "",
           idx_nofollow !== -1 ? row[idx_nofollow] : "",
           idx_text !== -1 ? row[idx_text] : "",
           idx_frame !== -1 ? row[idx_frame] : "",
           idx_form !== -1 ? row[idx_form] : "",
           idx_image !== -1 ? row[idx_image] : "",
           idx_sitewide !== -1 ? row[idx_sitewide] : ""
         ];
         combinedData.push(newRow);
      }
    } catch (e) {
      invalidFilesCount++;
      invalidFileNames.push(file.filename + " (Corrupted)");
    }
  }

  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let targetSheet = ss.getSheetByName("One Link Domain");

  if (shouldClearSheet && targetSheet) {
    targetSheet.clear();
  } else if (!targetSheet) {
    targetSheet = ss.insertSheet("One Link Domain");
  }

  // If the sheet is empty, write headers
  if (targetSheet.getLastRow() === 0) {
    const range = targetSheet.getRange(1, 1, 1, TARGET_HEADERS.length);
    range.setValues([TARGET_HEADERS]);
    range.setHorizontalAlignment("center");
    range.setVerticalAlignment("middle");
    range.setBorder(true, true, true, true, true, true);
    range.setBackground("#1E3A8A");
    range.setFontColor("#FFFFFF");
    range.setFontWeight("bold");
  }

  // Append data
  if (combinedData.length > 0) {
    const lastRow = targetSheet.getLastRow();
    const range = targetSheet.getRange(lastRow + 1, 1, combinedData.length, combinedData[0].length);
    range.setValues(combinedData);
  }
  
  return {
    filesUploaded: filesData.length,
    validFiles: validFiles,
    invalidFilesCount: invalidFilesCount,
    invalidFileNames: invalidFileNames,
    totalRowsImported: combinedData.length
  };
}

/**
 * Finalizes the upload by generating derivative sheets from "One Link Domain".
 */
function finalizeUploads() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  
  // Helper to create or clear sheet, write data, and apply premium formatting
  function writeToSheet(sheetName, sheetData) {
    let targetSheet = ss.getSheetByName(sheetName);
    if (targetSheet) {
      targetSheet.clear();
    } else {
      targetSheet = ss.insertSheet(sheetName);
    }
    
    if (sheetData.length > 0) {
      const range = targetSheet.getRange(1, 1, sheetData.length, sheetData[0].length);
      range.setValues(sheetData);
      
      const headerRange = targetSheet.getRange(1, 1, 1, sheetData[0].length);
      headerRange.setBackground("#1E3A8A"); // Dark Blue
      headerRange.setFontColor("#FFFFFF");
      headerRange.setFontWeight("bold");
    }
  }

  let oneLinkSheet = ss.getSheetByName("One Link Domain");
  if (!oneLinkSheet || oneLinkSheet.getLastRow() <= 1) return { success: true };

  const combinedData = oneLinkSheet.getDataRange().getValues();
  const EXPECTED_HEADERS = combinedData[0];
  
  const nofollowIndex = EXPECTED_HEADERS.indexOf("Nofollow");
  const pageAscoreIndex = EXPECTED_HEADERS.indexOf("Page ascore");
  const sitewideIndex = EXPECTED_HEADERS.indexOf("Sitewide");
  const imageIndex = EXPECTED_HEADERS.indexOf("Image");
  const textIndex = EXPECTED_HEADERS.indexOf("Text");
  const sourceUrlIndex = EXPECTED_HEADERS.indexOf("Source url");
  
  const targetUrlIndex = EXPECTED_HEADERS.indexOf("Target url");
  const insertIndex = targetUrlIndex !== -1 ? targetUrlIndex + 1 : EXPECTED_HEADERS.length;
  
  const tldHeaders = [...EXPECTED_HEADERS];
  tldHeaders.splice(insertIndex, 0, "Domain Name");
  
  const dofollowData = [EXPECTED_HEADERS];
  const nofollowData = [EXPECTED_HEADERS];
  const urNot0Data = [EXPECTED_HEADERS];
  const sitewideData = [EXPECTED_HEADERS];
  const imageData = [EXPECTED_HEADERS];
  const textData = [EXPECTED_HEADERS];
  const badTldData = [tldHeaders];
  const goodTldData = [tldHeaders];
  const rootData = [tldHeaders];
  const subData = [tldHeaders];
  
  const GOOD_TLDS = [".com", ".org", ".net", ".edu", ".co", ".in"];
  const TWO_PART_TLDS = [
    ".co.uk", ".org.uk", ".net.uk", ".com.au", ".net.au", ".org.au", 
    ".co.nz", ".co.in", ".net.in", ".org.in", ".co.jp", ".co.za"
  ];
  
  for (let i = 1; i < combinedData.length; i++) {
    const row = combinedData[i];
    
    if (nofollowIndex !== -1) {
      const isNofollow = String(row[nofollowIndex]).trim().toLowerCase() === "true";
      if (isNofollow) {
        nofollowData.push(row);
      } else {
        dofollowData.push(row);
        
        if (pageAscoreIndex !== -1) {
          const ascore = String(row[pageAscoreIndex]).trim();
          if (ascore !== "0") {
            urNot0Data.push(row);
            
            if (sitewideIndex !== -1) {
              const isSitewide = String(row[sitewideIndex]).trim().toLowerCase();
              if (isSitewide === "false") {
                sitewideData.push(row);
                
                if (imageIndex !== -1) {
                  const isImage = String(row[imageIndex]).trim().toLowerCase();
                  if (isImage === "false") {
                    imageData.push(row);
                    
                    if (textIndex !== -1) {
                      const isText = String(row[textIndex]).trim().toLowerCase();
                      if (isText === "true") {
                        textData.push(row);
                        
                        if (sourceUrlIndex !== -1) {
                          const sourceUrl = String(row[sourceUrlIndex]).trim();
                          let hostname = sourceUrl;
                          const match = sourceUrl.match(/^https?:\/\/([^\/]+)/i);
                          if (match && match[1]) {
                            hostname = match[1].replace(/^www\./i, '');
                          } else {
                            hostname = sourceUrl.split('/')[0].replace(/^www\./i, '');
                          }
                          hostname = hostname.toLowerCase();
                          
                          const newRow = [...row];
                          newRow.splice(insertIndex, 0, hostname);
                          
                          let isGood = false;
                          for (let j = 0; j < GOOD_TLDS.length; j++) {
                            if (hostname.endsWith(GOOD_TLDS[j])) {
                              isGood = true;
                              break;
                            }
                          }
                          
                          if (isGood) {
                            goodTldData.push(newRow);
                            
                            const dots = (hostname.match(/\./g) || []).length;
                            let isRoot = false;
                            
                            if (dots === 1) {
                              isRoot = true; 
                            } else if (dots === 2) {
                              isRoot = false;
                              for (let j = 0; j < TWO_PART_TLDS.length; j++) {
                                if (hostname.endsWith(TWO_PART_TLDS[j])) {
                                  isRoot = true; 
                                  break;
                                }
                              }
                            } else {
                              isRoot = false; 
                            }
                            
                            if (isRoot) {
                              rootData.push(newRow);
                            } else {
                              subData.push(newRow);
                            }
                          } else {
                            badTldData.push(newRow);
                          }
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
  
  if (nofollowIndex !== -1) {
    writeToSheet("Dofollow", dofollowData);
    writeToSheet("Nofollow", nofollowData);
    
    if (pageAscoreIndex !== -1) writeToSheet("UR not 0", urNot0Data);
    if (sitewideIndex !== -1) writeToSheet("Sitewide", sitewideData);
    if (imageIndex !== -1) writeToSheet("Image", imageData);
    if (textIndex !== -1) writeToSheet("Text", textData);
    if (sourceUrlIndex !== -1) {
      writeToSheet("Bad TLD", badTldData);
      writeToSheet("Good TLD", goodTldData);
      writeToSheet("Root", rootData);
      writeToSheet("Subdomain", subData);
    }
  }

  // --- Smart Index Generation & Update ---
  let indexSheet = ss.getSheetByName("Index");
  if (!indexSheet) {
    indexSheet = ss.getSheetByName("Sheet1");
    if (indexSheet) {
      indexSheet.setName("Index");
    } else {
      indexSheet = ss.insertSheet("Index", 0);
    }
  }

  const generatedSheets = [
    "One Link Domain", "Dofollow", "Nofollow", "UR not 0", 
    "Sitewide", "Image", "Text", "Bad TLD", "Good TLD", 
    "Root", "Subdomain"
  ];
  
  if (indexSheet.getLastRow() === 0) {
    indexSheet.appendRow(["Sr No.", "Filter", "Filter link"]);
  }

  const range = indexSheet.getDataRange();
  const values = range.getValues();
  const formulas = range.getFormulas();
  const foundSheets = {};
  
  // Update existing rows safely without deleting manual entries
  for (let i = 1; i < values.length; i++) {
    let filterName = String(values[i][1]).trim();
    if (formulas[i][1] && formulas[i][1].toUpperCase().includes('HYPERLINK')) {
       const match = formulas[i][1].match(/,\s*"([^"]+)"\)/);
       if (match) filterName = match[1];
    }
    
    const targetSheet = ss.getSheetByName(filterName);
    if (targetSheet) {
      foundSheets[filterName] = true;
      const sheetId = targetSheet.getSheetId();
      formulas[i][1] = `=HYPERLINK("#gid=${sheetId}", "${filterName}")`;
      let count = targetSheet.getLastRow() - 1;
      values[i][2] = count < 0 ? 0 : count;
    }
  }

  // Write values and formulas back
  range.setValues(values);
  for (let i = 1; i < values.length; i++) {
    if (formulas[i][1]) {
       indexSheet.getRange(i + 1, 2).setFormula(formulas[i][1]);
    }
  }

  // Append any missing generated sheets
  let srNo = values.length; 
  for (let j = 0; j < generatedSheets.length; j++) {
    const sName = generatedSheets[j];
    if (!foundSheets[sName]) {
      const targetSheet = ss.getSheetByName(sName);
      if (targetSheet) {
        const sheetId = targetSheet.getSheetId();
        let count = targetSheet.getLastRow() - 1;
        
        indexSheet.appendRow([srNo, "", count < 0 ? 0 : count]);
        const newRow = indexSheet.getLastRow();
        indexSheet.getRange(newRow, 2).setFormula(`=HYPERLINK("#gid=${sheetId}", "${sName}")`);
        srNo++;
      }
    }
  }
  
  // Formatting for Index Sheet
  const finalRange = indexSheet.getDataRange();
  finalRange.setHorizontalAlignment("center");
  finalRange.setVerticalAlignment("middle");
  finalRange.setBorder(true, true, true, true, true, true);
  
  const headerRange = indexSheet.getRange(1, 1, 1, 3);
  headerRange.setBackground("#1E3A8A");
  headerRange.setFontColor("#FFFFFF");
  headerRange.setFontWeight("bold");
  
  if (indexSheet.getLastRow() > 1) {
    indexSheet.getRange(2, 2, indexSheet.getLastRow() - 1, 1).setHorizontalAlignment("left");
  }

  // --- Hardcode "HOW TO USE" box ---
  setupHowToUseBox();

  return { success: true };
}

/**
 * Sets up the "API Input" sheet for the user to input their Semrush API Key and URLs.
 */
function setupApiInputSheet() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName("API Input");
  if (!sheet) {
    sheet = ss.insertSheet("API Input", 0);
  }
  sheet.clear();
  
  // Title and API Key
  sheet.getRange("A1").setValue("Semrush API Setup");
  sheet.getRange("A1").setFontWeight("bold").setFontSize(14);
  
  sheet.getRange("B2").setValue("Semrush API Key:");
  sheet.getRange("B2").setFontWeight("bold").setHorizontalAlignment("right");
  
  sheet.getRange("C2").setBackground("#FFF2CC").setBorder(true, true, true, true, false, false);
  
  // Headers for URLs
  const headers = ["Target URLs", "Status"];
  sheet.getRange("A4:B4").setValues([headers]);
  sheet.getRange("A4:B4").setBackground("#1E3A8A").setFontColor("#FFFFFF").setFontWeight("bold");
  sheet.setColumnWidth(1, 300);
  sheet.setColumnWidth(2, 200);
  
  // Info text
  sheet.getRange("A3").setValue("Paste your URLs below:");
  sheet.getRange("A3").setFontStyle("italic").setFontColor("#666666");
}

/**
 * Fetches data from Semrush API for each URL, filters to 1 link per referring domain, and processes it.
 */
function fetchAndProcessSemrushAPI() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("API Input");
  if (!sheet) {
    SpreadsheetApp.getUi().alert("API Input sheet not found. Please run 'Setup API Input Sheet' from the Backlink Tools menu first.");
    return;
  }
  
  const apiKey = sheet.getRange("C2").getValue().toString().trim();
  if (!apiKey) {
    SpreadsheetApp.getUi().alert("Please enter your Semrush API Key in cell C2 of the API Input sheet.");
    return;
  }
  
  const lastRow = sheet.getLastRow();
  if (lastRow < 5) {
    SpreadsheetApp.getUi().alert("Please enter Target URLs starting from cell A5.");
    return;
  }
  
  const urlsRange = sheet.getRange(5, 1, lastRow - 4, 1);
  const urls = urlsRange.getValues();
  const statusRange = sheet.getRange(5, 2, lastRow - 4, 1);
  const statuses = [];
  
  let combinedData = [];
  
  const TARGET_HEADERS = [
    "Page ascore", "Source url", "Target url", "Anchor", 
    "Nofollow", "Text", "Frame", "Form", "Image", "Sitewide"
  ];
  
  const ui = SpreadsheetApp.getUi();
  
  for (let i = 0; i < urls.length; i++) {
    const targetUrl = urls[i][0].toString().trim();
    if (!targetUrl) {
      statuses.push(["Skipped (Empty)"]);
      continue;
    }
    
    try {
      // export_columns is a REQUIRED parameter for type=backlinks.
      let apiUrl = `https://api.semrush.com/analytics/v1/?type=backlinks&target=${encodeURIComponent(targetUrl)}&target_type=url&key=${apiKey}&export_columns=page_ascore,source_url,target_url,anchor,nofollow,text,frame,form,image,sitewide`;
      
      let options = { muteHttpExceptions: true };
      
      const response = UrlFetchApp.fetch(apiUrl, options);
      const responseText = response.getContentText();
      
      if (response.getResponseCode() !== 200 || responseText.toUpperCase().startsWith("ERROR") || responseText.includes("Validation Error")) {
        statuses.push(["Error: " + responseText.substring(0, 100)]);
        console.error("Semrush API Error:", responseText);
        continue;
      }
      
      const csvData = Utilities.parseCsv(responseText);
      if (csvData.length <= 1) {
        statuses.push(["Success (No data)"]);
        continue;
      }
      
      const apiHeaders = csvData[0];
      const getIdx = (name) => apiHeaders.indexOf(name);
      
      const idx_page_ascore = getIdx("page_ascore");
      const idx_source_url = getIdx("source_url");
      const idx_target_url = getIdx("target_url");
      const idx_anchor = getIdx("anchor");
      const idx_nofollow = getIdx("nofollow");
      const idx_text = getIdx("text");
      const idx_frame = getIdx("frame");
      const idx_form = getIdx("form");
      const idx_image = getIdx("image");
      const idx_sitewide = getIdx("sitewide");
      
      if (idx_source_url === -1) {
         statuses.push(["Error: source_url column missing in API response"]);
         continue;
      }
      
      const seenDomains = new Set();
      let validRows = 0;
      
      for (let j = 1; j < csvData.length; j++) {
        const row = csvData[j];
        if (row.length <= idx_source_url) continue;
        
        const sourceUrl = row[idx_source_url];
        if (!sourceUrl) continue;
        
        let hostname = sourceUrl;
        const match = sourceUrl.match(/^https?:\/\/([^\/]+)/i);
        if (match && match[1]) {
          hostname = match[1].replace(/^www\./i, '');
        } else {
          hostname = sourceUrl.split('/')[0].replace(/^www\./i, '');
        }
        const domain = hostname.toLowerCase();
        
        if (!seenDomains.has(domain)) {
          seenDomains.add(domain);
          
          const newRow = [
             idx_page_ascore !== -1 ? row[idx_page_ascore] : "",
             idx_source_url !== -1 ? row[idx_source_url] : "",
             idx_target_url !== -1 ? row[idx_target_url] : "",
             idx_anchor !== -1 ? row[idx_anchor] : "",
             idx_nofollow !== -1 ? row[idx_nofollow] : "",
             idx_text !== -1 ? row[idx_text] : "",
             idx_frame !== -1 ? row[idx_frame] : "",
             idx_form !== -1 ? row[idx_form] : "",
             idx_image !== -1 ? row[idx_image] : "",
             idx_sitewide !== -1 ? row[idx_sitewide] : ""
          ];
          
          combinedData.push(newRow);
          validRows++;
        }
      }
      
      statuses.push([`Success (${validRows} filtered rows)`]);
      
    } catch (e) {
      statuses.push(["Exception: " + e.message]);
    }
  }
  
  statusRange.setValues(statuses);
  SpreadsheetApp.flush();
  
  if (combinedData.length === 0) {
    const details = statuses.map(s => s[0]).join('\n');
    ui.alert("No valid data was retrieved from the Semrush API.", "Details:\n" + details, ui.ButtonSet.OK);
    return;
  }
  
  // Ask user if they want to clear or append
  const response = ui.alert(
    "Data Fetched Successfully", 
    `Fetched ${combinedData.length} valid backlink rows.\n\nDo you want to clear existing data in 'One Link Domain' before importing this new API data? \n\nClick 'Yes' to clear, 'No' to append.`, 
    ui.ButtonSet.YES_NO_CANCEL
  );
  
  if (response === ui.Button.CANCEL || response === ui.Button.CLOSE) {
    return;
  }
  
  const shouldClearSheet = (response === ui.Button.YES);
  
  let targetSheet = ss.getSheetByName("One Link Domain");
  if (shouldClearSheet && targetSheet) {
    targetSheet.clear();
  } else if (!targetSheet) {
    targetSheet = ss.insertSheet("One Link Domain");
  }
  
  if (targetSheet.getLastRow() === 0) {
    const range = targetSheet.getRange(1, 1, 1, TARGET_HEADERS.length);
    range.setValues([TARGET_HEADERS]);
    range.setHorizontalAlignment("center");
    range.setVerticalAlignment("middle");
    range.setBorder(true, true, true, true, true, true);
    range.setBackground("#1E3A8A");
    range.setFontColor("#FFFFFF");
    range.setFontWeight("bold");
  }
  
  if (combinedData.length > 0) {
    const lastRow = targetSheet.getLastRow();
    const range = targetSheet.getRange(lastRow + 1, 1, combinedData.length, combinedData[0].length);
    range.setValues(combinedData);
  }
  
  // Finalize
  finalizeUploads();
  
  ui.alert("Success", `Data fetched and processed successfully! ${combinedData.length} rows added. Check the generated sheets.`, ui.ButtonSet.OK);
}
