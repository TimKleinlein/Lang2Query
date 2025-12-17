import { Component, ChangeDetectorRef } from '@angular/core';
import { HttpClient, HttpEventType, HttpClientModule } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';

export interface OntologyItem {
  name: string;
  scale: { unit: string | null; allowed_values: string[] | null };
  description?: string | null;
}


@Component({
  selector: 'app-generate-embedding',
  standalone: true,
  imports: [CommonModule, FormsModule, HttpClientModule],
  templateUrl: './generate-embedding.html',
  styleUrls: ['./generate-embedding.css']
})

export class GenerateEmbedding {
  message = '';
  selectedFile: File | null = null;
  uploadProgress: number | null = null;
  items: OntologyItem[] = [];

  // adjust to your real API base:
  private endpoint = 'http://127.0.0.1:8000/generate_embeddings/';
  // or: 'https://prototypes.cosy.bio/querybridge-api/generate_embeddings/'

  constructor(private http: HttpClient, private cdr: ChangeDetectorRef) { }

  onFileSelected(evt: Event) {
    const input = evt.target as HTMLInputElement;
    if (input.files && input.files.length) {
      const file = input.files[0];
      if (!file.name.toLowerCase().endsWith('.csv')) {
        this.message = 'Please upload a .csv file.';
        this.selectedFile = null;
        return;
      }
      this.selectedFile = file;
      this.message = '';
    }
  }

  upload() {
    if (!this.selectedFile) {
      this.message = 'No file selected.';
      return;
    }

    const formData = new FormData();
    formData.append('file', this.selectedFile, this.selectedFile.name);
    // include extra fields if your backend expects them:

    this.uploadProgress = 0;

    this.http.post(this.endpoint, formData, {
      observe: 'events',
      reportProgress: true,
      // DO NOT set Content-Type; HttpClient will set correct multipart boundary
    }).subscribe({
      next: (event: any) => {
        if (event.type === HttpEventType.UploadProgress && event.total) {
          this.uploadProgress = Math.round(100 * event.loaded / event.total);
          this.cdr.detectChanges();
        } else if (event.type === HttpEventType.Response) {
          this.message = 'Success: Ontologies saved.';
          this.uploadProgress = null;

          const body = event.body || {};
          const items = (body.items ?? []) as OntologyItem[];
          this.items = items;

          // persist for other components
          localStorage.setItem('ontologyItems', JSON.stringify(items));



          this.cdr.detectChanges();
        }
      },
      error: (err) => {
        // surface server error detail if available
        const detail = err?.error?.detail || err?.error?.message || err.message;
        this.message = 'Error: ' + detail;
        this.uploadProgress = null;
        this.cdr.detectChanges();
      }
    });
  }
}
