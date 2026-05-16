'use client';

import { useState, useCallback } from 'react';
import { convertToTajik } from '@/components/tajmon-core';

export default function TajikConverter() {
  const [input, setInput] = useState('');
  const [output, setOutput] = useState('');
  const [stats, setStats] = useState({ length: 0, changes: 0 });

  const handleConvert = useCallback(() => {
    if (!input.trim()) {
      setOutput('');
      setStats({ length: 0, changes: 0 });
      return;
    }
    
    const result = convertToTajik(input);
    setOutput(result);    
    let changes = 0;
    for (let i = 0; i < input.length; i++) {
      if (input[i] !== result[i]) changes++;
    }
    
    setStats({
      length: result.length,
      changes
    });
  }, [input]);

  return (
    <div className="max-w-4xl mx-auto p-6">
      <h1 className="text-3xl font-bold mb-2">Тоҷмон — Табдилдиҳандаи матн</h1>
      <p className="text-gray-600 mb-6">Клавиатураи русӣ → Ҳарфҳои тоҷикӣ (Қ, Ҷ, Ҳ, Ӯ, Ғ, Ӣ)</p>
      
      <textarea
        className="w-full p-4 border rounded-lg mb-4 font-mono"
        rows={6}
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder="Матни худро дар ин ҷо нависед..."
      />
      
      <button
        className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 mb-6"
        onClick={handleConvert}
      >
        Табдил додан →
      </button>
      
      {output && (
        <div className="border rounded-lg p-4 bg-gray-50">
          <div className="flex justify-between mb-2">
            <span className="font-semibold">Натиҷа:</span>
            <span className="text-sm text-gray-500">
              Тағйирот: {stats.changes} | Дарозӣ: {stats.length}
            </span>
          </div>
          <div className="font-mono whitespace-pre-wrap">{output}</div>
        </div>
      )}
    </div>
  );
}