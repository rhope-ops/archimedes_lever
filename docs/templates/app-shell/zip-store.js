/* Canonical Zero-Dependency Stored ZIP Builder (replaces duplicated CRC32/ZIP builders).
 * Network: none.
 * Writes: none (returns in-memory Uint8Array ZIP archive bytes).
 * Credentials: none.
 */
(function (global) {
  'use strict';

  var CRC_TABLE = new Uint32Array(256);
  for (var i = 0; i < 256; i++) {
    var c = i;
    for (var j = 0; j < 8; j++) {
      c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
    }
    CRC_TABLE[i] = c >>> 0;
  }

  /**
   * Compute standard IEEE CRC-32 checksum for byte array.
   * @param {Uint8Array} bytes - Input payload bytes.
   * @returns {number} Unsigned 32-bit CRC checksum.
   */
  function crc32(bytes) {
    var crc = 0xFFFFFFFF;
    for (var k = 0; k < bytes.length; k++) {
      crc = CRC_TABLE[(crc ^ bytes[k]) & 0xFF] ^ (crc >>> 8);
    }
    return (crc ^ 0xFFFFFFFF) >>> 0;
  }

  // Encode unsigned 16-bit little-endian integer.
  function u16(v) {
    return [v & 0xFF, (v >>> 8) & 0xFF];
  }

  // Encode unsigned 32-bit little-endian integer.
  function u32(v) {
    return [v & 0xFF, (v >>> 8) & 0xFF, (v >>> 16) & 0xFF, (v >>> 24) & 0xFF];
  }

  /**
   * Assemble local header and central directory header byte arrays for one entry.
   * @param {Uint8Array} nameBytes - UTF-8 filename bytes.
   * @param {Uint8Array} data - Entry content bytes.
   * @param {number} offset - Offset in local stream.
   * @returns {object} Object holding localHdr and cdHdr Uint8Arrays.
   */
  function buildEntryHeaders(nameBytes, data, offset) {
    var crc = crc32(data);
    var localHdr = new Uint8Array([].concat(
      [0x50, 0x4B, 0x03, 0x04],
      u16(20), u16(0x0800), u16(0),
      u16(0), u16(0x4E21),
      u32(crc), u32(data.length), u32(data.length),
      u16(nameBytes.length), u16(0)
    ));
    var cdHdr = new Uint8Array([].concat(
      [0x50, 0x4B, 0x01, 0x02],
      u16(20), u16(20), u16(0x0800), u16(0),
      u16(0), u16(0x4E21),
      u32(crc), u32(data.length), u32(data.length),
      u16(nameBytes.length), u16(0), u16(0), u16(0), u16(0),
      u32(0), u32(offset)
    ));
    return { localHdr: localHdr, cdHdr: cdHdr };
  }

  /**
   * Assemble a complete stored (method 0) ZIP archive from name/data entries.
   * @param {Array} entries - Array of {name, data} objects to archive.
   * @returns {Uint8Array} Valid stored ZIP archive bytes.
   */
  function buildStoredZipBytes(entries) {
    var enc = new TextEncoder();
    var chunks = [];
    var cd = [];
    var offset = 0;
    for (var idx = 0; idx < entries.length; idx++) {
      var entry = entries[idx];
      var nameBytes = enc.encode(String(entry.name || 'file'));
      var data = entry.data instanceof Uint8Array ? entry.data : enc.encode(typeof entry.data === 'string' ? entry.data : '');
      var hdrs = buildEntryHeaders(nameBytes, data, offset);
      chunks.push(hdrs.localHdr, nameBytes, data);
      cd.push(hdrs.cdHdr, nameBytes);
      offset += hdrs.localHdr.length + nameBytes.length + data.length;
    }
    var cdSize = 0;
    for (var m = 0; m < cd.length; m++) { cdSize += cd[m].length; }
    var eocd = new Uint8Array([].concat(
      [0x50, 0x4B, 0x05, 0x06], u16(0), u16(0),
      u16(entries.length), u16(entries.length), u32(cdSize), u32(offset), u16(0)
    ));
    var out = new Uint8Array(offset + cdSize + eocd.length);
    var pos = 0;
    for (var a = 0; a < chunks.length; a++) { out.set(chunks[a], pos); pos += chunks[a].length; }
    for (var b = 0; b < cd.length; b++) { out.set(cd[b], pos); pos += cd[b].length; }
    out.set(eocd, pos);
    return out;
  }

  global.RhopeZip = { crc32: crc32, buildStoredZipBytes: buildStoredZipBytes };
})(window);
