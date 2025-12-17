import { ComponentFixture, TestBed } from '@angular/core/testing';

import { GenerateQuery } from './generate-query';

describe('GenerateQuery', () => {
  let component: GenerateQuery;
  let fixture: ComponentFixture<GenerateQuery>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [GenerateQuery]
    })
    .compileComponents();

    fixture = TestBed.createComponent(GenerateQuery);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
