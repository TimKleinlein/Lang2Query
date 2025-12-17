import { ComponentFixture, TestBed } from '@angular/core/testing';

import { ControlGeneratedQuery } from './control-generated-query';

describe('ControlGeneratedQuery', () => {
  let component: ControlGeneratedQuery;
  let fixture: ComponentFixture<ControlGeneratedQuery>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ControlGeneratedQuery]
    })
    .compileComponents();

    fixture = TestBed.createComponent(ControlGeneratedQuery);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
