import { NextResponse } from 'next/server';
import { convertToTajik } from '@/components/tajmon-core';

export async function POST(request: Request) {
  try {
    const { text } = await request.json();
    
    if (!text || typeof text !== 'string') {
      return NextResponse.json({ result: '' });
    }
    
    const result = convertToTajik(text);
    
    return NextResponse.json({ result });
  } catch (error) {
    console.error('Conversion error:', error);
    return NextResponse.json(
      { error: 'Conversion failed' },
      { status: 500 }
    );
  }
}