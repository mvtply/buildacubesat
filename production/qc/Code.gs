function saveQC() {
  const ss = SpreadsheetApp.getActive();
  const shIn = ss.getSheetByName('Input');
  const shData = ss.getSheetByName('Data');
  const ui = SpreadsheetApp.getUi();

  // Layout
  const PART_CELL = 'B3';
  const ORDER_CELL = 'B4';
  const PRODUCT_CELL = 'B5';

  const REQUIRED_START_ROW = 10;
  const REQUIRED_END_ROW   = 14;
  const SPOT_ROW           = 15;
  const SPOT_START_ROW     = 16;

  const NAME_COL = 2;     // B
  const NOMINAL_COL = 3;  // C
  const ACTUAL_COL = 4;   // D

  // Header values
  const partName  = String(shIn.getRange(PART_CELL).getValue()).trim();
  const orderId   = String(shIn.getRange(ORDER_CELL).getValue()).trim();
  const productNo = String(shIn.getRange(PRODUCT_CELL).getValue()).trim();
  const ts = Math.floor(Date.now() / 1000);

  if (!partName || !orderId || !productNo) {
    return ui.alert('Please fill Part, PCBWay Order ID, and PCBWay Product No. before saving.');
  }

  const missing = [];
  const toWrite = [];

  // ----- Required
  const reqRange = shIn.getRange(REQUIRED_START_ROW, NAME_COL, REQUIRED_END_ROW - REQUIRED_START_ROW + 1, 3);
  const reqVals = reqRange.getValues();

  reqVals.forEach(([name, nominal, actual]) => {
    if (name !== '' && nominal !== '') {
      if (actual === '' && actual !== 0) {
        missing.push(name);
      } else {
        toWrite.push(['', ts, partName, orderId, productNo, name, actual, nominal]);
      }
    }
  });

  if (missing.length) {
    const res = ui.alert(
      'Missing required measurement(s):\n• ' + missing.join('\n• ') +
      '\n\nDo you want to save the existing measurements anyway?',
      ui.ButtonSet.YES_NO
    );
    if (res === ui.Button.NO) return;
  }

  // ----- Spot checks
  const lastRow = shIn.getLastRow();
  if (lastRow >= SPOT_START_ROW) {
    const spotRange = shIn.getRange(SPOT_START_ROW, NAME_COL, lastRow - SPOT_START_ROW + 1, 3);
    const spotVals = spotRange.getValues();
    spotVals.forEach(([name, nominal, actual]) => {
      if (name !== '' && actual !== '' && actual !== null) {
        toWrite.push(['', ts, partName, orderId, productNo, name, actual, nominal]);
      }
    });
  }

  if (!toWrite.length) {
    return ui.alert('Nothing to save — no completed measurements found.');
  }

  // ----- Store (A–H)
  const colA = shData.getRange('A:A').getValues();
  const lastA = colA.map(r => r[0]).filter(v => v !== '' && v !== null).length;
  const startRow = lastA + 1;

  shData.getRange(startRow, 1, toWrite.length, 8).setValues(toWrite);

  // ----- Clear actual values only
  shIn.getRange(REQUIRED_START_ROW, ACTUAL_COL, REQUIRED_END_ROW - REQUIRED_START_ROW + 1, 1).clearContent();
  if (lastRow >= SPOT_START_ROW) {
    shIn.getRange(SPOT_START_ROW, ACTUAL_COL, lastRow - SPOT_START_ROW + 1, 1).clearContent();
  }

  ui.alert('Saved ' + toWrite.length + ' measurement(s).');

  shIn.getRange('D10').activate();
}
