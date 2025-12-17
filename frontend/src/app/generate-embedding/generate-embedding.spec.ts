import { ComponentFixture, TestBed } from '@angular/core/testing';

import { GenerateEmbedding } from './generate-embedding';

describe('GenerateEmbedding', () => {
  let component: GenerateEmbedding;
  let fixture: ComponentFixture<GenerateEmbedding>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [GenerateEmbedding]
    })
    .compileComponents();

    fixture = TestBed.createComponent(GenerateEmbedding);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
