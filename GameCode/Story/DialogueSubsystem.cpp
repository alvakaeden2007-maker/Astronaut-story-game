#include "DialogueSubsystem.h"

#include "Engine/GameInstance.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "StoryStateSubsystem.h"

DEFINE_LOG_CATEGORY_STATIC(LogStoryDialogue, Log, All);

bool UDialogueSubsystem::StartDialogue(UDataTable* Table, FName StartRow, AActor* Speaker)
{
	if (!Table || !Table->FindRow<FDialogueRow>(StartRow, TEXT("StartDialogue")))
	{
		UE_LOG(LogStoryDialogue, Warning, TEXT("StartDialogue: row '%s' not found in %s"), *StartRow.ToString(), *GetNameSafe(Table));
		return false;
	}
	CurrentTable = Table;
	CurrentSpeaker = Speaker;
	GoTo(StartRow);
	return true;
}

void UDialogueSubsystem::GoTo(FName Row)
{
	const FDialogueRow* Data = (CurrentTable && !Row.IsNone()) ? CurrentTable->FindRow<FDialogueRow>(Row, TEXT("Dialogue")) : nullptr;
	if (!Data)
	{
		if (!Row.IsNone())
		{
			UE_LOG(LogStoryDialogue, Warning, TEXT("Dialogue row '%s' not found - ending"), *Row.ToString());
		}
		EndDialogue();
		return;
	}

	CurrentRow = Row;
	UStoryStateSubsystem* State = GetGameInstance()->GetSubsystem<UStoryStateSubsystem>();
	if (State && !Data->SetsFlag.IsNone())
	{
		State->SetFlag(Data->SetsFlag);
	}

	CurrentChoices.Reset();
	for (const FDialogueChoice& Choice : Data->Choices)
	{
		if (Choice.RequiresFlag.IsNone() || (State && State->HasFlag(Choice.RequiresFlag)))
		{
			CurrentChoices.Add(Choice);
		}
	}

	if (Data->Voice)
	{
		UGameplayStatics::PlaySound2D(GetGameInstance(), Data->Voice);
	}
	OnLine.Broadcast(*Data, CurrentChoices);
}

void UDialogueSubsystem::Advance()
{
	if (!CurrentTable || HasChoices())
	{
		return;
	}
	const FDialogueRow* Data = CurrentTable->FindRow<FDialogueRow>(CurrentRow, TEXT("Dialogue"));
	GoTo(Data ? Data->NextRow : NAME_None);
}

void UDialogueSubsystem::Choose(int32 ChoiceIndex)
{
	if (!CurrentTable || !CurrentChoices.IsValidIndex(ChoiceIndex))
	{
		return;
	}
	const FDialogueChoice Choice = CurrentChoices[ChoiceIndex];
	if (!Choice.SetsFlag.IsNone())
	{
		if (UStoryStateSubsystem* State = GetGameInstance()->GetSubsystem<UStoryStateSubsystem>())
		{
			State->SetFlag(Choice.SetsFlag);
		}
	}
	GoTo(Choice.NextRow);
}

void UDialogueSubsystem::EndDialogue()
{
	const bool bWasActive = CurrentTable != nullptr;
	CurrentTable = nullptr;
	CurrentSpeaker.Reset();
	CurrentRow = NAME_None;
	CurrentChoices.Reset();
	if (bWasActive)
	{
		OnEnded.Broadcast();
	}
}
