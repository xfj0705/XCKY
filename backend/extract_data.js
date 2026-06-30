#!/usr/bin/env node
/**
 * 数据提取脚本 v2：从现有 HTML/JS 文件中提取硬编码数据，输出为 JSON
 */
const fs = require('fs');
const path = require('path');

const SITE_DIR = path.resolve(__dirname, '..');
const OUTPUT = path.join(__dirname, 'extracted_data.json');

const result = { papers: [], universities: [], topics: [] };

// ---- 1. 提取 paper_data.js ----
try {
    console.log('[papers] 正在提取...');
    const raw = fs.readFileSync(path.join(SITE_DIR, 'paper_data.js'), 'utf8');
    // 创建一个 fake window 对象，然后 eval 整个文件
    const sandbox = {};
    eval('var window = sandbox; ' + raw);
    const data = sandbox.PAPER_DATA;
    if (!data) throw new Error('PAPER_DATA 未定义');
    for (const [univId, info] of Object.entries(data)) {
        for (const item of info.items) {
            result.papers.push({
                university_id: univId,
                src: info.src || '',
                year: info.year || '',
                notice: info.notice || '',
                type: item.type,
                question: item.q,
                answer: item.a
            });
        }
    }
    console.log(`[papers] OK: ${result.papers.length} 道真题`);
} catch (e) {
    console.error(`[papers] FAIL: ${e.message}`);
    console.error(e.stack);
}

// ---- 2. 提取 universities.html 中的 universities 数组 ----
try {
    console.log('[universities] 正在提取...');
    const raw = fs.readFileSync(path.join(SITE_DIR, 'universities.html'), 'utf8');
    // 找到 const universities = [ 开始的位置
    const startIdx = raw.indexOf('const universities = [');
    if (startIdx === -1) throw new Error('找不到 universities 数组');
    
    // 从 [ 开始，找到匹配的 ] 
    const bracketStart = raw.indexOf('[', startIdx);
    let depth = 0;
    let endIdx = -1;
    for (let i = bracketStart; i < raw.length; i++) {
        if (raw[i] === '[') depth++;
        else if (raw[i] === ']') {
            depth--;
            if (depth === 0) { endIdx = i; break; }
        }
    }
    if (endIdx === -1) throw new Error('找不到数组结束位置');
    
    const arrayStr = raw.substring(bracketStart, endIdx + 1);
    const arr = eval('(' + arrayStr + ')');
    
    result.universities = arr.map(u => ({
        id: u.id,
        name: u.name,
        city: u.city,
        level: JSON.stringify(u.level || []),
        score_subject: (u.score && u.score[0]) || '',
        score_num: u.scoreNum || 0,
        ratio: u.ratio || '',
        difficulty: u.difficulty || 0,
        years: u.years || '',
        fee: u.fee || '',
        plan: u.plan || '',
        books: JSON.stringify(u.books || []),
        feature: u.feature || ''
    }));
    console.log(`[universities] OK: ${result.universities.length} 所院校`);
} catch (e) {
    console.error(`[universities] FAIL: ${e.message}`);
    console.error(e.stack);
}

// ---- 3. 提取 topics.html 中的 topics 数组 ----
try {
    console.log('[topics] 正在提取...');
    const raw = fs.readFileSync(path.join(SITE_DIR, 'topics.html'), 'utf8');
    const startIdx = raw.indexOf('const topics = [', raw.indexOf('<script>'));
    if (startIdx === -1) throw new Error('找不到 topics 数组');
    
    const bracketStart = raw.indexOf('[', startIdx);
    let depth = 0;
    let endIdx = -1;
    for (let i = bracketStart; i < raw.length; i++) {
        if (raw[i] === '[') depth++;
        else if (raw[i] === ']') {
            depth--;
            if (depth === 0) { endIdx = i; break; }
        }
    }
    if (endIdx === -1) throw new Error('找不到数组结束位置');
    
    const arrayStr = raw.substring(bracketStart, endIdx + 1);
    const arr = eval('(' + arrayStr + ')');
    
    result.topics = arr.map(t => ({
        id: t.id,
        name: t.name,
        icon: t.icon || '',
        color: t.color || '',
        bg: t.bg || '',
        progress: t.progress || 0,
        subtitle: t.sub || '',
        core: JSON.stringify(t.core || []),
        keywords: JSON.stringify(t.keywords || []),
        cases: JSON.stringify(t.cases || []),
        method: JSON.stringify(t.method || []),
        recommend: t.recommend || '',
        reading: JSON.stringify(t.reading || [])
    }));
    console.log(`[topics] OK: ${result.topics.length} 个专题`);
} catch (e) {
    console.error(`[topics] FAIL: ${e.message}`);
    console.error(e.stack);
}

// ---- 输出 ----
fs.writeFileSync(OUTPUT, JSON.stringify(result, null, 2), 'utf8');
console.log(`\n[DONE] 数据已写入: ${OUTPUT}`);
console.log(`  院校: ${result.universities.length} | 真题: ${result.papers.length} | 专题: ${result.topics.length}`);

if (result.universities.length === 0 && result.papers.length === 0 && result.topics.length === 0) {
    process.exit(1);
}
