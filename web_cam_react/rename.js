/*
 * Copyright (c) 2026 by hqwang, All Rights Reserved.
 *
 * @Software     : VScode
 * @Author       : hqwang
 * @Date         : 2026-02-09 14:08:32
 * @LastEditTime : 2026-02-09 16:22:35
 * @Description  :
 */
import fs from "fs/promises";
import path from "path";

const templateName = "react_app_template";
const newName = process.argv[2];

if (!newName) {
  console.error("❌ Please provide a new name");
  process.exit(1);
}

// 只处理文本类文件，防止损坏图片等二进制文件
const TEXT_EXTENSIONS = new Set([
  ".js",
  ".ts",
  ".jsx",
  ".tsx",
  ".json",
  ".css",
  ".html",
  ".md",
]);
const IGNORE_DIRS = new Set(["node_modules", ".git", "dist", ".next"]);

async function processFiles(dir) {
  const files = await fs.readdir(dir, { withFileTypes: true });

  for (const file of files) {
    const fullPath = path.join(dir, file.name);
    if (file.name === "rename.js") continue;

    if (file.isDirectory()) {
      if (IGNORE_DIRS.has(file.name)) continue; // 跳过 node_modules

      await processFiles(fullPath);
    } else {
      const ext = path.extname(fullPath);

      if (TEXT_EXTENSIONS.has(ext) && file.name !== "rename.js") {
        await replaceInFile(fullPath);
      }
    }
  }
}

async function replaceInFile(filePath) {
  try {
    const content = await fs.readFile(filePath, "utf-8");
    if (content.includes(templateName)) {
      const newContent = content.replaceAll(templateName, newName);
      await fs.writeFile(filePath, newContent, "utf-8");
      console.log(`✅ Updated: ${filePath}`);
    }
  } catch (err) {
    console.error(`⚠️ Failed to process ${filePath}:`, err.message);
  }
}
console.log(`🚀 Replacing "${templateName}" with "${newName}"...`);
processFiles("./").then(() => console.log("✨ Done!"));
